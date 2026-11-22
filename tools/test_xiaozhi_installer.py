#!/usr/bin/env python3
"""Run the public installer against disposable clones of the pinned upstream source."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
V253 = "addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1"
V260 = "4de00aed740595a8713b01f8332b9b2cf30685bc"
SOURCES = {}


def git(checkout, *args):
    return subprocess.check_output(["git", "-C", str(checkout), *args])


def snapshot(checkout):
    """Capture tracked, untracked and ignored target files, plus staged changes."""
    files = {}
    for file in checkout.rglob("*"):
        name = file.relative_to(checkout)
        if name.parts[0] == ".git":
            continue
        if file.is_symlink():
            files[name] = file.readlink()
        elif file.is_file():
            files[name] = (stat.S_IMODE(file.stat().st_mode), hashlib.sha256(file.read_bytes()).hexdigest())
        else:
            files[name] = stat.S_IMODE(file.stat().st_mode)
    return files, git(checkout, "diff", "--cached", "--binary")


class InstallerTest(unittest.TestCase):
    def checkout(self, commit):
        source = SOURCES.get(commit)
        if source is None:
            self.skipTest(f"provide the upstream checkout at {commit}")
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        checkout = Path(work.name) / "xiaozhi"
        git(work.name, "clone", "--quiet", "--no-checkout", str(source.resolve()), str(checkout))
        git(checkout, "checkout", "--quiet", "--detach", commit)
        return checkout

    def install(self, checkout, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "tools/apply_xiaozhi.py"), str(checkout), *args],
            text=True,
            capture_output=True,
        )

    def assert_refuses(self, checkout, message, *args):
        before = snapshot(checkout)
        result = self.install(checkout, *args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertEqual(snapshot(checkout), before)

    def test_v260_s3_uses_stock_board_and_installs_faces(self):
        checkout = self.checkout(V260)
        board = "main/boards/bread-compact-wifi"
        result = self.install(checkout, "--target", "esp32s3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(git(checkout, "diff", "HEAD", "--", board), b"")
        self.assertTrue((checkout / "components/animated_faces/include/animated_faces.h").is_file())
        adapter = (checkout / "main/display/oled_display.h").read_text()
        self.assertIn("PreviewAnimatedExpression", adapter)
        lock = (checkout / "dependencies.lock").read_text().splitlines()
        self.assertIn("target: esp32s3", lock)
        self.assertIn("  txp666/otto-emoji-gif-component:", lock)

    def test_v260_c3_installs_the_4mb_example(self):
        checkout = self.checkout(V260)
        result = self.install(checkout, "--target", "esp32c3")
        self.assertEqual(result.returncode, 0, result.stderr)
        board = checkout / "main/boards/oled-faces-c3"
        config = json.loads((board / "config.json").read_text())
        self.assertEqual(config["target"], "esp32c3")
        build = config["builds"][0]
        self.assertEqual(build["name"], "oled-faces-c3-4mb")
        self.assertIn('CONFIG_PARTITION_TABLE_CUSTOM_FILENAME="partitions/v2/4m.csv"', build["sdkconfig_append"])

    def test_v260_c3_installs_a_c3_lock(self):
        checkout = self.checkout(V260)
        result = self.install(checkout, "--target", "esp32c3")
        self.assertEqual(result.returncode, 0, result.stderr)
        lock = (checkout / "dependencies.lock").read_text()
        self.assertIn("target: esp32c3", lock.splitlines())
        self.assertNotIn("  txp666/otto-emoji-gif-component:", lock.splitlines())

    def test_v260_s3_refuses_a_modified_stock_board(self):
        checkout = self.checkout(V260)
        config = checkout / "main/boards/bread-compact-wifi/config.h"
        with config.open("a") as file:
            file.write("\n// local edit\n")
        self.assert_refuses(checkout, "Conflicting build inputs", "--target", "esp32s3")

    def test_v253_default_installs_the_c3_lock_and_original_adapter(self):
        checkout = self.checkout(V253)
        result = self.install(checkout)
        self.assertEqual(result.returncode, 0, result.stderr)
        lock = (checkout / "dependencies.lock").read_bytes()
        self.assertEqual(hashlib.sha256(lock).hexdigest(),
                         "34742c293efdb6b8bcff4450a78377f74b1e35c848adf3f2a77f33c8a4f74c57")
        self.assertTrue((checkout / "main/boards/oled-faces-c3/oled_faces_c3.cc").is_file())
        adapter = (checkout / "main/display/oled_display.cc").read_bytes()
        self.assertEqual(hashlib.sha256(adapter).hexdigest(),
                         "9478fedba3524b1615dfd1539ba140cd22bbe97516ad9efff593bee2b6f972e7")

    def test_unknown_revision_is_refused_without_changes(self):
        checkout = self.checkout(V260)
        git(checkout, "-c", "user.name=Installer Test", "-c", "user.email=installer@example.test",
            "commit", "--quiet", "--allow-empty", "-m", "Unsupported source revision")
        self.assert_refuses(checkout, "Wrong XiaoZhi commit", "--target", "esp32s3")

    def test_v260_requires_a_target(self):
        checkout = self.checkout(V260)
        self.assert_refuses(checkout, "v2.6.0 requires --target")

    def test_v260_rejects_the_c3_lock_for_an_s3_install(self):
        checkout = self.checkout(V260)
        c3_lock = ROOT / "examples/xiaozhi/v2.6.0/dependencies.esp32c3.lock"
        (checkout / "dependencies.lock").write_bytes(c3_lock.read_bytes())
        self.assert_refuses(checkout, "Different dependency lock", "--target", "esp32s3")

    def test_v260_rejects_a_modified_oled_adapter(self):
        checkout = self.checkout(V260)
        header = checkout / "main/display/oled_display.h"
        with header.open("a") as file:
            file.write("\n// local edit\n")
        self.assert_refuses(checkout, "Refusing to overwrite modified/existing file", "--target", "esp32s3")

    def test_v260_rejects_a_modified_root_build_file(self):
        checkout = self.checkout(V260)
        with (checkout / "CMakeLists.txt").open("a") as file:
            file.write("\n# local edit\n")
        self.assert_refuses(checkout, "Conflicting build inputs", "--target", "esp32s3")

    def test_v260_rejects_a_deleted_base_display_header(self):
        checkout = self.checkout(V260)
        header = "main/display/lvgl_display/lvgl_display.h"
        (checkout / header).unlink()
        self.assert_refuses(checkout, "Conflicting build inputs", "--target", "esp32s3")
        git(checkout, "add", "--update", "--", header)
        self.assert_refuses(checkout, "Conflicting build inputs", "--target", "esp32s3")

    def test_v260_rejects_an_existing_component(self):
        checkout = self.checkout(V260)
        component = checkout / "components/animated_faces"
        component.mkdir(parents=True)
        (component / "custom.txt").write_text("a local animated_faces component\n")
        self.assert_refuses(checkout, "Component already exists", "--target", "esp32s3")

    def test_v260_rejects_a_repeated_install(self):
        checkout = self.checkout(V260)
        result = self.install(checkout, "--target", "esp32s3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_refuses(checkout, "Refusing to overwrite modified/existing file", "--target", "esp32s3")

    @unittest.skipIf(os.geteuid() == 0, "requires directory permissions to limit the installer")
    def test_v260_restores_original_files_if_a_destination_write_fails(self):
        checkout = self.checkout(V260)
        boards = checkout / "main/boards"
        original_mode = stat.S_IMODE(boards.stat().st_mode)
        boards.chmod(0o555)
        try:
            self.assert_refuses(checkout, "Permission denied", "--target", "esp32s3")
        finally:
            boards.chmod(original_mode)
        result = self.install(checkout, "--target", "esp32s3")
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xiaozhi-2-5", type=Path, help="upstream checkout at the 2.5.3 pin")
    parser.add_argument("--xiaozhi-2-6", type=Path, help="upstream checkout at the 2.6.0 pin")
    parser.add_argument("tests", nargs="*", help="optional unittest test names")
    options = parser.parse_args()
    if not options.xiaozhi_2_5 and not options.xiaozhi_2_6:
        parser.error("provide at least one pinned upstream checkout")
    SOURCES.update({V253: options.xiaozhi_2_5, V260: options.xiaozhi_2_6})
    unittest.main(argv=[sys.argv[0], *options.tests])
