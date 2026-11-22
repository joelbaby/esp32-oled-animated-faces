# XiaoZhi 2.6 compatibility

## Outcome

Add support for stock XiaoZhi v2.6.0 with SSD1306 128x64 on ESP32-S3, including the XH-S3E-AI V1.0 running the bread-compact-wifi-128x64 profile. Preserve the existing pinned XiaoZhi 2.5.3 ESP32-C3 integration and validate the same v2.6.0 adapter on the C3 example.

## Requirements

- Keep the animation assets, player, decoder and public interfaces shared and unchanged.
- Select the integration by exact supported upstream revision: 2.5.3 `addb1ed59bd71e09a6a5e0c52ad2f1c474aa8ca1` and v2.6.0 `4de00aed740595a8713b01f8332b9b2cf30685bc`.
- Preserve the existing legacy installation invocation and example configuration. Reject unsupported revisions, conflicting source edits and existing installations before mutating the target.
- Use version- and target-appropriate dependencies. Never install a C3 lockfile as an S3 lockfile.
- Retain the 128x64 layout: top 16 rows for status, lower 48 for faces. Preserve emotion fallback, non-restarting repeated cues, preview restoration, visibility and power-save behavior, and safe display lifecycle/locking.
- Use the stock S3 board profile with display SDA41/SCL42 and existing audio/network settings. Do not add speculative amplifier-enable or touch changes.
- Provide build instructions for v2.6.0 S3 and C3 with English interface and Hi ESP. The C3 example retains its original GPIO wiring, 4MB flash layout and no-PSRAM compatibility.
- Preserve existing 2.5.3 source support and historical validation records. Document physical tests separately from builds. Stock S3 physical success does not establish faces integration success.
- Keep the release allowlist and source manifest coherent, with no private device identifiers, credentials, host paths or recovery data in public files.

## Agreed test boundaries

1. Installer CLI: successful installation on supported revisions; rejection without mutation for unknown revisions, modified targets and conflicting existing installations/dependencies.
2. Production OLED adapter public methods: layout, emotion fallback, preview restoration, visibility/sleep and lifecycle behavior.
3. Complete firmware build: legacy 2.5.3/C3 regression, v2.6.0/S3 and v2.6.0/C3, with configuration and partition-fit checks.

Existing player, asset and decoration checks remain regression coverage. No physical board flashing is included in this repository-update task.

## Delivery

Develop on `codex/xiaozhi-2.6-s3-faces` from `f070910eba0fceed1f8ae74f95fa518d7fc3cc94`. Review standards and spec compliance, then publish the reviewed branch. Keep `main` unchanged. Other feature repositories and the existing custom C3 firmware are out of scope.

## Review clarification

The v2.6.0 adapter must preserve expression/phase through the real base display's sleep/wake calls and safely detach display rendering before panel teardown. Review found that the legacy patch's host stub did not cover these inherited behaviors. Keep the legacy 2.5.3 patch and board example byte-identical; explicitly document those legacy limitations rather than claiming the new fixes apply to it. This task adds corrected v2.6.0 behavior without silently changing the older integration.

The supported installer input is a clean pinned source tree: reject tracked staged or working-tree changes before mutation, including root build files and inherited display classes. Generated build inputs/dependency locks remain subject to the documented target-specific policy.
