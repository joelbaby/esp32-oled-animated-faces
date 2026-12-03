#!/usr/bin/env python3
"""Install the exact faces patch for a pinned XiaoZhi checkout."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
INTEGRATION = ROOT / "examples/xiaozhi"
COMPONENT = Path("components/animated_faces")
LOCKFILE = Path("dependencies.lock")
COMPONENT_FILES = ("CMakeLists.txt", "idf_component.yml", "include", "third_party")


class InstallError(Exception):
    pass


def git(directory, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(directory), *args], text=True,
    ).strip()


def sha256(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def integration_for(head, target):
    versions = json.loads((ROOT / "versions.json").read_text())
    legacy = versions["xiaozhi"]
    current = versions["xiaozhi_v2_6"]
    if head == legacy["commit"]:
        target = target or "esp32c3"
        if target != "esp32c3":
            raise InstallError("XiaoZhi 2.5.3 supports only --target esp32c3")
        lock = INTEGRATION / LOCKFILE
        expected_hash = legacy["dependencies_lock_sha256"]
        integration = INTEGRATION
    elif head == current["commit"]:
        if target is None:
            raise InstallError("XiaoZhi v2.6.0 requires --target esp32c3 or --target esp32s3")
        integration = INTEGRATION / current["version"]
        expected_hash = current["dependencies_lock_sha256"][target]
        lock = integration / f"dependencies.{target}.lock"
    else:
        raise InstallError("Wrong XiaoZhi commit; use a pinned clean checkout in docs/XIAOZHI.md")
    if sha256(lock) != expected_hash:
        raise InstallError(f"Shipped dependency lock hash mismatch: {lock.name}")
    return integration, lock, target


def checked_path(checkout, relative):
    """Reject link traversal and non-directory parents before reading or writing."""
    relative = Path(relative)
    if relative.is_absolute() or ".." in relative.parts:
        raise InstallError(f"Invalid integration path: {relative}")
    file = checkout / relative
    for parent in reversed(relative.parents):
        directory = checkout / parent
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise InstallError(f"Refusing unsafe parent path: {parent}")
    if file.is_symlink():
        raise InstallError(f"Refusing symbolic link: {relative}")
    return file


def check_destination(checkout, records, source_lock, target):
    for name, record in records.items():
        file = checked_path(checkout, name)
        if file.exists() and not file.is_file():
            raise InstallError(f"Refusing to overwrite modified/existing file: {name}")
        actual = sha256(file) if file.exists() else None
        if actual != record["before"]:
            raise InstallError(f"Refusing to overwrite modified/existing file: {name}")
    if checked_path(checkout, COMPONENT).exists():
        raise InstallError("Component already exists; use a fresh checkout")
    lock = checked_path(checkout, LOCKFILE)
    if lock.exists() and (not lock.is_file() or sha256(lock) != sha256(source_lock)):
        raise InstallError("Different dependency lock exists; use a fresh checkout")
    edited = git(checkout, "status", "--porcelain=v1", "--untracked-files=no")
    if edited:
        raise InstallError(f"Conflicting build inputs:\n{edited}")
    protected = [
        "main/boards/oled-faces-c3", "main/idf_component.yml", "scripts/build.py",
        "sdkconfig.defaults", f"sdkconfig.defaults.{target}",
    ]
    if target == "esp32s3":
        protected.extend(("main/boards/bread-compact-wifi", "partitions/v2/16m.csv"))
    else:
        protected.append("partitions/v2/4m.csv")
    untracked = git(checkout, "ls-files", "--others", "--exclude-standard", "--", *protected)
    if untracked:
        raise InstallError(f"Conflicting build inputs:\n{untracked}")


def stage_install(checkout, stage, integration, records, source_lock):
    git(stage, "init", "--quiet", "--template=")
    for name, record in records.items():
        if record["before"] is not None:
            destination = stage / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(checkout / name, destination)

    git(stage, "apply", str(integration / "animated-faces.patch"))
    patched_files = {
        file.relative_to(stage).as_posix()
        for file in stage.rglob("*")
        if file.is_file() and file.relative_to(stage).parts[0] != ".git"
    }
    if patched_files != records.keys():
        raise InstallError("Patched files differ from the integration manifest")
    for name, record in records.items():
        file = stage / name
        if not file.is_file() or sha256(file) != record["after"]:
            raise InstallError(f"Installed patch hash mismatch: {name}")

    component = stage / COMPONENT
    component.mkdir(parents=True)
    for name in COMPONENT_FILES:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, component / name)
        else:
            shutil.copyfile(source, component / name)
    shutil.copyfile(source_lock, stage / LOCKFILE)


def publish(checkout, stage, paths):
    """Install verified files and restore the original tree if a write fails."""
    backups = stage / ".backups"
    backups.mkdir()
    completed = []
    directories = []
    try:
        for relative in paths:
            destination = checkout / relative
            for parent in reversed(Path(relative).parents):
                directory = checkout / parent
                if not directory.exists():
                    directory.mkdir()
                    directories.append(directory)
            backup = None
            if destination.exists():
                backup = backups / str(len(completed))
                shutil.copy2(destination, backup)
            source = stage / relative
            completed.append((source, destination, backup))
            os.replace(source, destination)
    except BaseException:
        for source, destination, backup in reversed(completed):
            if source.exists():
                continue
            if backup is not None:
                os.replace(backup, destination)
            elif destination.is_dir():
                shutil.rmtree(destination)
            else:
                destination.unlink()
        for directory in reversed(directories):
            directory.rmdir()
        raise


def install(checkout, target):
    if Path(git(checkout, "rev-parse", "--show-toplevel")).resolve() != checkout:
        raise InstallError("Supply the root of the XiaoZhi checkout")
    head = git(checkout, "rev-parse", "HEAD")
    integration, source_lock, target = integration_for(head, target)
    records = json.loads((integration / "patch-files.json").read_text())
    guard = Path(git(checkout, "rev-parse", "--absolute-git-dir")) / "animated-faces-install.lock"
    try:
        guard.mkdir()
    except FileExistsError as error:
        raise InstallError("Another faces installation holds the checkout lock") from error
    try:
        check_destination(checkout, records, source_lock, target)
        with tempfile.TemporaryDirectory(prefix=".animated-faces-", dir=checkout) as temporary:
            stage = Path(temporary)
            stage_install(checkout, stage, integration, records, source_lock)
            check_destination(checkout, records, source_lock, target)
            paths = [*records, COMPONENT]
            if not (checkout / LOCKFILE).exists():
                paths.append(LOCKFILE)
            publish(checkout, stage, paths)
    finally:
        guard.rmdir()

    print(f"Installed pinned faces module/display patch for {target}.")
    print("Build only the board matching your physical wiring; see docs/XIAOZHI.md.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--target", choices=("esp32c3", "esp32s3"))
    parser.add_argument("--canonical-board", action="store_true")
    parser.add_argument("--remove", action="store_true", help="Remove the canonical adapter")
    options = parser.parse_args()
    try:
        if options.canonical_board:
            if options.target != "esp32c3":
                raise InstallError("Canonical board adapter requires --target esp32c3")
            from canonical_board import install as install_canonical
            install_canonical(options.checkout.resolve(), options.remove)
        elif options.remove:
            raise InstallError("Removal is supported only for the canonical adapter")
        else:
            install(options.checkout.resolve(), options.target)
    except (InstallError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
