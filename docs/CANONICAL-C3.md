# Canonical C3 integration

The canonical Pocket C3 hardware comes from joelbaby/esp32-board-support.
Use a reviewed exact revision and its direct integration guide; install the board
once into XiaoZhi 4de00aed740595a8713b01f8332b9b2cf30685bc, then:

    python3 tools/apply_xiaozhi.py "$XIAOZHI" --target esp32c3 --canonical-board

This adapter installs only the display component, display implementation and its
CMake dependency. It does not define wiring, install the old OLED-Faces example
board, choose Wi-Fi or update policy, or require Sounds/Willow.

Faces supplies the optional board recovery hook: show the OLED, restore contrast
127, leave display power saving, and restore the animated face. Preview registration
belongs to the display adapter. An absent display remains the board's NoDisplay.
Five-second provisioning recovery does not require Faces.

Remove Faces before the board using the same command with --remove.
Modified installed files or unexpected component files cause refusal.
Older pinned examples remain historical integrations, with their issued locks
unchanged. They are not the wiring authority for this new profile.

## Exact draft integration inputs

Board owner: https://github.com/joelbaby/esp32-board-support.git at
945985ff2e268b5a40caf74fadc57308a3aa71c6.
Faces adapter source: ff01f771f3706f8cb92fb017e1532e8ffc9e5f1e.
These are exact source candidates; remote availability is verified at draft delivery.
The compatibility record is documentation metadata and does not change installed firmware.
