# Animated Faces source releases

| Source release | Immutable Git commit | Scope |
| --- | --- | --- |
| `v0.1.0-rc3.builder.1` | `b32f91021d41bece84ef8179a9a2c558c6837623` | Reviewed XiaoZhi 2.6.0 display integration, including S3 |
| `v0.1.0-rc3` | `110b81c869b00bf4de0779147852b6755a57087b` | Original standalone and XiaoZhi 2.5.3 prerelease |

The integration release tags the exact source the firmware builder already
consumes. The component version in `idf_component.yml` and the asset version
in `VERSION` are both still `0.1.0-rc3` at that commit. Use
[the XiaoZhi guide](XIAOZHI.md) for direct integration, or the public
[firmware builder](https://github.com/joelbaby/esp32-firmware-builder)
for the locked `native-s3-faces` profile. These are software releases.
Device acceptance of this integration is pending.

## Check and export the tagged source

From the repository root, compare the annotated tag's peeled commit against
the release record before making an archive. Export from the Git object to
exclude local files, then compare the independently regenerated allowlist
manifest with the release manifest.

```sh
set -eu
tag=v0.1.0-rc3.builder.1
revision=b32f91021d41bece84ef8179a9a2c558c6837623
test "$(git rev-parse "refs/tags/$tag^{commit}")" = "$revision"
work=$(mktemp -d)
mkdir "$work/tree"
git archive "$revision" | tar -x -C "$work/tree"
python3 "$work/tree/tools/export_source.py" "$work/source"
cmp "$work/tree/SOURCE-MANIFEST.json" "$work/source/SOURCE-MANIFEST.json"
git ls-tree -r --name-only "$revision" > "$work/tree-files"
sed 's/^/\.\//' "$work/tree-files" | LC_ALL=C sort > "$work/expected"
(cd "$work/source" && find . -type f | LC_ALL=C sort) > "$work/actual"
cmp "$work/expected" "$work/actual"
```

The integration tree contains 81 allowlisted files and their checksum manifest,
including player and decoder source, procedural animation generation inputs,
derived assets and previews, standalone example source, checked XiaoZhi patches,
dependency locks, host tests, and the three MIT notice files. See
[provenance](PROVENANCE.md) for original Otto and XiaoZhi attribution and the
basis for shipping the generated assets. Keep the notices with any source
export. Review SDK and managed-component obligations separately for firmware
distribution. The source archive contains no firmware image.

Run `python3 tools/test.py` and `python3 tools/test_decorations.py` using the
pinned Python dependencies in [host setup](HOST-SETUP.md). For XiaoZhi changes,
run the guarded installer and actual display adapter checks in
[development](DEVELOPMENT.md), then the affected locked firmware profiles.
For a firmware release, require the full advertised builder matrix and record
the firmware and SDK revisions and checksums with the outputs.

For a future source version, review the prospective Git inventory and
provenance, update and verify the release manifest, then use a new annotated
tag and record its peeled commit. Publish the owner revision before updating
the builder catalog and regenerating the affected profile locks in a separate
review. Existing lock files retain the full commit they selected.

## Original experimental 0.1.0-rc3 prerelease

Repository: [joelbaby/esp32-oled-animated-faces](https://github.com/joelbaby/esp32-oled-animated-faces).
Tag: `v0.1.0-rc3`. This is an experimental source-only prerelease; no firmware binaries are distributed.

Suggested description (hardware statement scoped in README):

> 21 Otto-derived animated expressions for 128×64 monochrome OLEDs. Lightweight
> ESP32-C3 source player, SSD1306 demo and pinned XiaoZhi integration; no PSRAM.

Topics: `esp32`, `esp32-c3`, `oled`, `ssd1306`, `128x64`, `animated-eyes`,
`animated-faces`, `emoji`, `robot-face`, `animation`, `esp-idf`, `otto`, `xiaozhi`.
Search phrases in the README are natural descriptions, not measured search volume.

Release description: a small MIT derivative port of Otto's 21 expressions to a
128×48 monochrome animation area below an OLED status bar. Includes compressed
flash assets, allocation-free C++ player, reproducible offline generator, SSD1306
standalone example, pinned standard-XiaoZhi source patch, actual-assets preview
and beginner install/backup/rollback guides. Build/render verification is recorded;
new hardware acceptance remains pending. No audio-quality fix is claimed.

## Layout

```text
include/                 reusable player/decoder/compiled assets
third_party/             original source, licences and provenance
examples/standalone/     minimal IDF SSD1306 display program
examples/xiaozhi/        pinned standard source patch and dependency lock
tools/                   generation, tests, checked install/export helpers
tests/                   public-player verification
docs/                    beginner guides, provenance and validation
```

## Checklist used for the initial source export

1. Read validation/provenance and confirm remaining hardware limitations are acceptable
   for an explicitly experimental source release; run the physical test before
   claiming this extracted integration is hardware-tested.
2. Choose the final owner, repository name and visibility. Review all allowlisted
   files, MIT notices, contact-sheet labels and release description.
3. Export a fresh source directory with `tools/export_source.py`, check its manifest
   and compare it with the reviewed candidate. Do not copy the containing workspace,
   evidence/build directories or old whole-firmware release.
4. Only after authorization, initialize **fresh Git history in that export** (no
   inherited firmware history), add only the reviewed manifest, create the GitHub
   repository, commit/tag the source and push. No automation here runs these steps.
5. Set description/topics; enable a release/tag and attach the reviewed source
   archive/checksums if desired. Use an experimental label and link hardware limits.
6. Consumers should pin the resulting immutable repository commit or tag. Use the commit behind `v0.1.0-rc3` for this release;
   archive SHA256/`SOURCE-MANIFEST.json` additionally identify source contents.

Do not publish firmware read back from a device, private backups/NVS, credentials,
MAC/device IDs, private endpoints, captures, local absolute paths or configured
binaries. This source candidate contains none of those categories by design and
has an allowlist/marker audit, not a proof against every possible secret format.

This revision improves only five decorative overlays. Eyes and the other 16
expressions are unchanged. New generated assets require a consumer firmware
rebuild; previous frozen firmware binaries are not this source revision.
