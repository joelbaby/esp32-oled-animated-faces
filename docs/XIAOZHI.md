# XiaoZhi source integration for SSD1306 128×64

The faces adapter builds into [standard XiaoZhi](https://github.com/78/xiaozhi-esp32)
and uses the existing display task. Choose the pinned version and board profile
that match your hardware. Each profile requires a firmware rebuild and a separate
device installation.

| XiaoZhi | Example board | Flash and PSRAM | Faces validation |
|---|---|---|---|
| v2.6.0 | ESP32-S3 bread-compact-wifi-128x64 | 16 MiB flash, 8 MiB octal PSRAM profile | Firmware build and host adapter |
| v2.6.0 | ESP32-C3 oled-faces-c3-4mb | 4 MiB flash, no PSRAM required | Firmware build and host adapter |
| 2.5.3 | ESP32-C3 oled-faces-c3-4mb | 4 MiB flash, no PSRAM required | Firmware build and host adapter |

Physical acceptance of faces is pending. The S3 profile uses the upstream board
configuration for the **XH-S3E-AI V1.0** with its SSD1306 128×64 OLED. Stock
firmware was tested on that hardware separately.

| Connection | S3 stock profile | C3 example |
|---|---|---|
| SSD1306 SDA / SCL (128×64, address 0x3c) | GPIO41 / GPIO42 | GPIO20 / GPIO10 |
| Microphone WS / SCK / SD | GPIO4 / GPIO5 / GPIO6 | GPIO1 / GPIO2 / GPIO8 |
| Speaker WS / BCLK / DIN | GPIO16 / GPIO15 / GPIO7 | GPIO1 / GPIO2 / GPIO3 |
| BOOT / action | GPIO0 | GPIO9 |

The S3 retains upstream simplex I²S, display orientation and GPIO47 touch
mapping. The C3 uses upstream NoAudioCodecDuplex at a shared 24 kHz clock.
Match the wiring to the chosen profile, use 3.3 V-compatible signals and common
ground, and power off before wiring.

## 1. Prepare the host

Complete [host setup](HOST-SETUP.md) for the selected target. Run these commands
from the faces source root with the pinned ESP-IDF environment active.

## 2. Install and build one profile

Use a fresh upstream checkout for each profile. The installer selects the patch
by commit and checks tracked source, staged changes, files the patch will write,
and the target-specific dependency lock before installing. Keep your working
firmware and local edits in a separate directory.

### XiaoZhi v2.6.0 on ESP32-S3

```bash
mkdir -p work/xiaozhi-2.6-s3
git -C work/xiaozhi-2.6-s3 init
git -C work/xiaozhi-2.6-s3 remote add origin https://github.com/78/xiaozhi-esp32.git
git -C work/xiaozhi-2.6-s3 fetch --depth 1 origin 4de00aed740595a8713b01f8332b9b2cf30685bc
git -C work/xiaozhi-2.6-s3 checkout --detach FETCH_HEAD
python3 tools/apply_xiaozhi.py work/xiaozhi-2.6-s3 --target esp32s3

cd work/xiaozhi-2.6-s3
python3 scripts/build.py bread-compact-wifi --name bread-compact-wifi-128x64 --language en-US --wake-word hiesp
```

Expect `bread-compact-wifi-128x64` / `esp32s3`, English and `wn9_hiesp`.
The build uses the stock `partitions/v2/16m.csv` layout and AFE WakeNet.

### XiaoZhi v2.6.0 on ESP32-C3

```bash
mkdir -p work/xiaozhi-2.6-c3
git -C work/xiaozhi-2.6-c3 init
git -C work/xiaozhi-2.6-c3 remote add origin https://github.com/78/xiaozhi-esp32.git
git -C work/xiaozhi-2.6-c3 fetch --depth 1 origin 4de00aed740595a8713b01f8332b9b2cf30685bc
git -C work/xiaozhi-2.6-c3 checkout --detach FETCH_HEAD
python3 tools/apply_xiaozhi.py work/xiaozhi-2.6-c3 --target esp32c3

cd work/xiaozhi-2.6-c3
python3 scripts/build.py oled-faces-c3 --name oled-faces-c3-4mb --language en-US --wake-word hiesp
```

Expect `oled-faces-c3-4mb` / `esp32c3`, English and `wn9s_hiesp`.
The example uses `partitions/v2/4m.csv` and ESP WakeNet.

### XiaoZhi 2.5.3 on ESP32-C3

The original installer command defaults to ESP32-C3 at this pin.

```bash
mkdir -p work/xiaozhi
git -C work/xiaozhi init
git -C work/xiaozhi remote add origin https://github.com/78/xiaozhi-esp32.git
git -C work/xiaozhi fetch --depth 1 origin addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1
git -C work/xiaozhi checkout --detach FETCH_HEAD
python3 tools/apply_xiaozhi.py work/xiaozhi

cd work/xiaozhi
python3 scripts/build.py oled-faces-c3 --name oled-faces-c3-4mb --language en-US --wake-word hiesp
```

Expect the same C3 board identity, partition layout, language and Hi ESP model.

Both v2.6.0 installations require `--target`. Use the same target in your build
and keep separate checkouts for C3 and S3. The upstream build needs Internet access
to obtain or verify dependencies. It produces `build/xiaozhi.bin` and
`build/merged-binary.bin` without flashing. See [validation](VALIDATION.md) for
the image and configuration checks.

## 3. Back up, then choose to install

Connect the matching board with a USB data cable. Follow the [backup and recovery
guide](RECOVERY.md) before writing firmware. Run the command from the root of the
selected XiaoZhi checkout after verifying your private backup.

```bash
idf.py -p PORT flash monitor
```

Replace `PORT` with your actual serial port. Full `flash` writes the selected
bootloader, partition table, application and generated assets/initial metadata.
A partition-layout change or initial OTA metadata can make old provisioning
unusable; some stored data can be overwritten. This is not presented as a
provisioning-preserving app-only update. Do not run `erase-flash`.

**Device actions:** reset if needed, follow standard XiaoZhi Wi-Fi setup and cloud
activation, then test BOOT/action, microphone, speaker and conversation. A stock
OTA update can replace the S3 faces firmware. Reapply the matching integration
when rebuilding for a supported upgrade. The C3 profile has a factory app partition.
No personal activation code, endpoint or Wi-Fi credential belongs in a public log.
Exit serial monitor with Ctrl+].

## 4. Verify the faces

Look for the normal status bar in rows 0–15 and animated eyes in rows 16–63.
Cloud emotion labels select the matching Otto expression; `smile` aliases `happy`,
unknown or missing labels use `neutral`. Repeating the same cue does not restart
its animation. The 80 ms LVGL timer runs on the existing display task, not the
audio task. Duplicate frame IDs skip decode and invalidate.

This patch overlays the lower subtitle/emotion content with a full-width face.
The top status/notification UI and low-battery popup remain. Application code can
call `SetAnimatedFacesVisible(false)` on OledDisplay to restore normal lower text,
and `true` to resume faces. On v2.6.0, hiding the animation or entering power-save
pauses the current phase. When a preview expires during sleep, waking restores
the latest live emotion.

The C3 example adds one MCP tool, `self.display.preview_expression`, with a string
`expression`. Ask the assistant to invoke it with `happy` (or another name below),
or invoke it through your XiaoZhi tool client. It previews for three seconds then
restores the most recent live cloud emotion. If a cloud service does not expose
that tool, test through application code calling `PreviewAnimatedExpression()`.
The stock S3 board exposes the display API for application code. Physical and
cloud acceptance of the C3 tool is pending.

The 2.5.3 example retains its original adapter. The base display's sleep and wake
cues can replace its live emotion. The legacy teardown locks the face timer and
canvas cleanup, then deletes the panel while the display is still registered with
the port.
The v2.6.0 adapter drains notifications and detaches rendering before releasing
the panel and I/O. The [validation guide](VALIDATION.md) describes the legacy host
test limits.

Supported names: `neutral`, `happy`, `laughing`, `funny`, `sad`, `angry`, `crying`,
`loving`, `embarrassed`, `surprised`, `shocked`, `thinking`, `winking`, `cool`,
`relaxed`, `delicious`, `kissy`, `confident`, `sleepy`, `silly`, `confused`.

Check all expressions, status visibility, preview restoration, text/face toggle,
sleep/wake, normal conversation, provisioning and BOOT recovery before accepting
a physical installation. The standalone demo cycles all expressions automatically.
Audio gaps/stalls from the separate firmware are not solved by this module.

### Encourage expressive emotion tags

On your XiaoZhi configuration page, append the following to **Role Introduction**
without replacing the rest of your character/role instructions, then save:

```text
## use emote tags
Remember to send system emote tags during your output so that our output is as expressive as possible. Emotions can change at the start, middle or end of a sentence.
```

This is a suggested role instruction, not firmware code. The 21 supported names
are listed above; unknown labels fall back to neutral. The service/model controls
which emotion tags actually arrive, so the instruction encourages expressive
output rather than guaranteeing tag placement or frequency.

## Other upstream board variants

To adapt another board, keep its source configuration and verify its display
controller, wiring, SDK settings and target-specific dependency lock separately.
The adapter draws faces only in OledDisplay's 128×64 layout. Other boards and
controllers are outside the tested profiles above.

## Uninstall

Rebuild a fresh checkout of your previous pinned firmware, or restore a private
full-flash backup using the [recovery guide](RECOVERY.md). Keep your original
working source and backup intact.
