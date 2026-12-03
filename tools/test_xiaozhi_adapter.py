#!/usr/bin/env python3
"""Compile the exact installed standard OledDisplay source against real LVGL and host port stubs."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess
ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout", type=Path, help="Pinned XiaoZhi with faces patch installed and managed components fetched")
p.add_argument("--build", type=Path, help="Host build directory (default depends on XiaoZhi revision)")
p.add_argument("--cmake", default="cmake")
p.add_argument("--canonical-board", action="store_true")
a = p.parse_args()
checkout = a.checkout.resolve()
head = subprocess.check_output(["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True).strip()
versions = json.loads((ROOT / "versions.json").read_text())
integration = ROOT / "examples/xiaozhi"
build = ROOT / "build/standard-adapter"
current = head == versions["xiaozhi_v2_6"]["commit"]
if current:
    revision = versions["xiaozhi_v2_6"]["version"]
    integration /= revision
    build = build.with_name(f"{build.name}-{revision}")
elif head != versions["xiaozhi"]["commit"]:
    raise SystemExit("Wrong XiaoZhi source commit")
if a.build:
    build = a.build.resolve()
version = versions["host_adapter_test"]
lvgl = checkout / "managed_components/lvgl__lvgl"
checksums = lvgl / "CHECKSUMS.json"
if (lvgl / ".component_hash").read_text().strip() != version["component_hash"] or hashlib.sha256(checksums.read_bytes()).hexdigest() != version["checksums_sha256"]:
    raise SystemExit("LVGL dependency differs from the pinned registry source")
for item in json.loads(checksums.read_text())["files"]:
    if hashlib.sha256((lvgl / item["path"]).read_bytes()).hexdigest() != item["hash"]:
        raise SystemExit("LVGL source checksum mismatch: " + item["path"])
if a.canonical_board:
    if not current: raise SystemExit("Canonical adapter requires 2.6.0")
    integration /= "canonical"
records = json.loads((integration / "patch-files.json").read_text())
production = build / "production"
production.mkdir(parents=True, exist_ok=True)
for name in ["main/display/oled_display.cc", "main/display/oled_display.h"]:
    source = checkout / name
    if hashlib.sha256(source.read_bytes()).hexdigest() != records[name]["after"]:
        raise SystemExit("Adapter differs from reviewed production patch: " + name)
    shutil.copyfile(source, production / source.name)
    assert source.read_bytes() == (production / source.name).read_bytes()
if current:
    base_name = "main/display/lvgl_display/lvgl_display.cc"
    base = subprocess.check_output(["git", "-C", str(checkout), "show", f"{head}:{base_name}"])
    if base != (checkout / base_name).read_bytes():
        raise SystemExit("LVGL base display differs from the pinned source")
    methods = (
        (b"LvglDisplay::LvglDisplay()", b"bool LvglDisplay::SetTextFont"),
        (b"LvglDisplay::~LvglDisplay()", b"void LvglDisplay::SetStatus"),
        (b"void LvglDisplay::ShowNotification(const char* notification", b"void LvglDisplay::UpdateStatusBar"),
        (b"void LvglDisplay::SetPowerSaveMode(bool on)", b"bool LvglDisplay::SnapshotToJpeg"),
    )
    definitions = [b'#include "lvgl_display.h"\n\n']
    for first, next_method in methods:
        start = base.index(first)
        definitions.append(base[start:base.index(next_method, start)])
    (production / "lvgl_display_methods.cc").write_bytes(b"".join(definitions))
subprocess.run([a.cmake, "-S", str(ROOT / "tests/xiaozhi"), "-B", str(build),
                "-DXIAOZHI=" + str(checkout), "-DPRODUCTION=" + str(production),
                "-DFACES=" + str(ROOT), f"-DXIAOZHI_V26={int(current)}", f"-DFACES_CANONICAL={int(a.canonical_board)}", "-DCMAKE_BUILD_TYPE=Debug"], check=True)
subprocess.run([a.cmake, "--build", str(build), "-j", "4"], check=True)
subprocess.run([str(build / "adapter_test")], check=True)
