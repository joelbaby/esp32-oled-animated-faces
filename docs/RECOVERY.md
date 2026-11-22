# Backup, installation problems and rollback

No device was flashed to prepare this candidate. The commands below are procedures
for a later intentional hardware installation, not evidence that one occurred.

## Save your current firmware privately

Activate the pinned ESP-IDF environment, which supplies esptool 5.6. Replace
`PORT` with your actual serial device (for example `/dev/ttyACM0`). Run
`python -m esptool --port PORT flash-id` and match the chip and reported flash
size to the correct procedure below.

**Device actions:** connect a USB data cable. If connection fails, hold BOOT while
resetting or powering the board, then release BOOT to enter ROM download mode.

### ESP32-C3 with 4 MiB flash

```bash
python -m esptool --chip esp32c3 --port PORT read-flash 0 0x400000 backup-before-faces.bin
sha256sum backup-before-faces.bin > backup-before-faces.bin.sha256
python -m esptool --chip esp32c3 --port PORT verify-flash 0 backup-before-faces.bin
```

### ESP32-S3 with 16 MiB flash

```bash
python -m esptool --chip esp32s3 --port PORT read-flash 0 0x1000000 backup-before-faces.bin
sha256sum backup-before-faces.bin > backup-before-faces.bin.sha256
python -m esptool --chip esp32s3 --port PORT verify-flash 0 backup-before-faces.bin
```

Keep the backup and checksum in a private directory for that device, outside
any repository or shared release. Full readbacks contain device provisioning
and Wi-Fi credentials. For a different flash size, use that board's documented
backup procedure.

A full flash writes bootloader/partition/app/assets addresses specified by that
build. Different partition tables or metadata can invalidate/overwrite existing
stored data, even without `erase-flash`. Neither example promises to preserve
provisioning when replacing another firmware. A source-only app update is possible
only after independently verifying identical partitions, assets and compatibility;
this beginner path deliberately uses a backed-up full installation.

## Restore the previous firmware

**Device actions:** enter ROM download mode with BOOT/reset if needed.
**Terminal — with your private original backup, correct port and same device.**
Set `CHIP` to `esp32s3` if you backed up the S3 profile.

```bash
CHIP=esp32c3
sha256sum -c backup-before-faces.bin.sha256
python -m esptool --chip "$CHIP" --port PORT write-flash 0 backup-before-faces.bin
python -m esptool --chip "$CHIP" --port PORT verify-flash 0 backup-before-faces.bin
```

**Device actions:** reset/power-cycle. Check the original firmware starts and its
network/provisioning still works. Restoring a full backup also restores its stored
credentials; keep it private. Source rollback is an alternative: build/flash your
known-good previous source/configuration, then provision as needed.

## Common errors

| Symptom | Fix / expected result |
|---|---|
| `idf.py: command not found` | Activate the exact SDK in this terminal; see host setup. |
| Export asks for unrelated compiler tools | Register a reused SDK path with `idf_tools.py install --targets esp32c3` or `--targets esp32s3` as appropriate. The fresh setup script registers its target. |
| Component registry connection error | Check Internet/DNS/proxy access to Espressif component registry; retry the build. Do not edit managed components to bypass it. |
| Wrong pin or installer refuses changed file | Use a fresh checkout at the documented hash. Save your edits; do not reset/discard them. |
| Decoder/generation check differs | Use Python 3.12 and the pinned Pillow 10.2.0; verify upstream hashes. Do not regenerate with arbitrary versions. |
| `Permission denied` opening serial port | Check Linux dialout/serial permissions and reconnect/relogin after a group change; close other serial programs. |
| No serial connection | USB data cable, correct port, BOOT/reset ROM download mode. |
| Blank OLED / I²C timeout | Power off; verify 3.3 V/ground, SDA/SCL, 0x3c address and exact SSD1306 128×64 controller. Rebuild configured pins. |
| Only top status or old static emoji | Confirm the selected display is OledDisplay at 128×64 and the new build was installed; see source patch. |
| Large first build / missing assets | Allow all pinned component/model downloads and enough disk. Do not disable unrelated upstream assets to hide a failing build. |
| Build fits, device misbehaves | Build success does not establish hardware correctness. Restore the private backup; report exact board/controller and nonprivate errors. |

Do not erase NVS, burn eFuses or change audio/network settings as a face-animation
troubleshooting step. Preserve board-specific physical recovery behavior.
