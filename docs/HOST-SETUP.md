# Host setup (tested Linux path)

Use Linux Mint 22.3 x86_64 / Ubuntu 24.04 with Python 3.12.3. Other hosts need their
ESP-IDF host prerequisites and are not covered by the tested commands here.
Open a terminal at the root of the faces source checkout or unpacked source
archive that contains this guide. The original `v0.1.0-rc3` tag covers the
standalone C3 and XiaoZhi 2.5.3 examples. Use a source revision with the
[v2.6.0 integration](XIAOZHI.md) for the newer XiaoZhi profiles.

**Terminal — install host packages** (sudo may ask for your computer password):

```bash
sudo apt-get update
sudo apt-get install -y git wget flex bison gperf python3 python3-pip python3-venv cmake ninja-build ccache libffi-dev libssl-dev dfu-util libusb-1.0-0 build-essential
```

**Terminal — install the exact SDK and toolchain in this source directory**

Run `bash tools/setup_idf.sh esp32s3` for the S3 profile, or
`bash tools/setup_idf.sh esp32c3,esp32s3` to install both toolchains. For C3 only,
use the default command shown here. Then activate the SDK.

```bash
bash tools/setup_idf.sh
export IDF_TOOLS_PATH="$PWD/.tools/espressif"
source .tools/esp-idf/export.sh
idf.py --version
```

Expected: ESP-IDF 6.1 at commit `9a97f6c54ec638111ce55cd36581b3c192f15207`.
The full commit, rather than the moving `release/v6.1` branch, is authoritative.
The installer downloads public SDK/submodule/tool packages. It does not touch a
connected device. A new terminal needs the `export` and `source` commands again.
Use several GB of free disk. Do not mix this pin with an existing IDF 5.x setup.

Optional host-only asset tests require a separate Python virtual environment (an
isolated set of Python packages). They are not needed to play shipped assets:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements.txt
.venv/bin/python tools/test.py
```

Expected: 884 exact-frame comparisons, player checks and exact regeneration pass.
Do not install a different Pillow version for reproducibility.

## Reusing a pinned toolchain (separate cache path)

The initial validation reused C3 compilers and the IDF Python environment with a
separate **clean** SDK checkout. A later cold dependency run is recorded separately
in VALIDATION.md. To reuse your own existing pinned cache,
set these to your own clean SDK and installed tools directory:

```bash
export FACES_IDF_PATH="/path/to/clean/pinned/esp-idf"
export IDF_TOOLS_PATH="/path/to/installed/espressif-tools"
python3 "$FACES_IDF_PATH/tools/idf_tools.py" install --targets esp32c3
source "$FACES_IDF_PATH/export.sh"
```

Use `--targets esp32s3` or `--targets esp32c3,esp32s3` when you need S3 tools.
The install command registers the selected targets for this SDK path so export.sh
can find the right tools. Use this procedure if you already have the pinned SDK.
