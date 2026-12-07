# SpaimicCat Recovery Project (SCRP)
Custom TWRP 3.7.0 recovery for Samsung Galaxy A10 (SM-A105F). Stage 1: theme overlay repack.

1. Put the stock TWRP `recovery.img` in `base/` (see sha256 file), or attach it to a GitHub Release tagged `base-twrp-3.7.0`.
2. Edit files in `overlay/` and icons in `icons/src/`.
3. Push, or run **Actions > Build SCRP recovery > Run workflow**.
4. Download the artifact. Flash `SCRP-N-sm-a105f.tar.md5` in Odin (AP slot).

Size limit: 55,574,528 bytes (recovery partition). The build fails if exceeded.
TWRP is GPLv3: keep the credit and publish source if you distribute builds.
