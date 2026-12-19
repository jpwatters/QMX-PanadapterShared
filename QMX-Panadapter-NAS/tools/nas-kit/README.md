# Rebuild QMX-Panadapter-NAS on each new upstream release

`make-qmx-panadapter-nas.sh` downloads the newest release tag of
https://github.com/SteffenLav/qmx-panadapter (only that release, ~40 MB, not the
whole history; a dropped connection is retried up to three times) and applies
the NAS ("network radio") commits in `patches/`.

**The kit travels with the build.** Every build copies this kit (the two scripts,
this README and the current `patches/`) into `tools/nas-kit` of the new
`~/src/QMX-Panadapter-NAS`, so the next version can be built from
`~/src/QMX-Panadapter-NAS/tools/nas-kit`. Run from there, the script first copies
itself to a temporary folder, because a rebuild moves that folder to the archive.

**When `git am` cannot merge, the kit rebases.** `git am --3way` can only merge
a patch whose "before" files are in the download, and a patch made on top of
earlier ones names files (the README above all) that no longer exist once
upstream has changed them ("sha1 information is lacking"). The kit then tries
again the way a port is done by hand: it applies the series on `SERIES_BASE`,
where every patch fits, and rebases it onto the new release - a real three-way
merge for each patch. It accepts the result only if the rebase has no conflict
and upstream's `check_dirty_bits` and `check_drawer_sections` find no settings
bit or drawer section used twice (a clash git cannot see: both sides add a
different line with the same number). Otherwise it stops as before and changes
nothing. A rebased build still needs the usual checks before it is marked tested.

* `patches/` - the NAS series (55 patches). It applies to upstream **v2.4.0** as it
  is (ported 2026-12-18; built, not yet flashed or tested on the Tab5).
  v1.23.1-NAS was flashed and marked tested on 2026-10-31. v1.20.5-NAS was
  built, flashed and marked tested on 2026-10-23 with the series before it,
  which is in git history and in Shared's kit. `SERIES_BASE` in the script names
  the release the patches were made against. Each build writes the release into
  the README's Version line, the CMake version fallback and the relay README, so
  they name the release they were built on. The ports that needed hand work:
  * the relay's settings bit is DIRTY_RELAY **173** with DIRTY_WORDS **6** (192
    bits): upstream's v2.4.0 took 171-172 (CW send speed, keyer restore); v2.3.0 took 169-170 (HamQTH lookup login); v2.1.2 took 163-168 (spectrum height, FT8/FT4 band hop,
    TXCQ period, hop split, WSPR hop stay); v2.0.2 took 161 (RTTY contest) and
    162 (TX subnet interlock); v2.0.0 raised DIRTY_WORDS to 6 itself and took 160 for RTTY
    (earlier: 159 in v1.26.1, 157-158 in v1.24.2, 152-156 in v1.24.1).
    check_dirty_bits is clean, 18 free - patch 0001;
  * (v2.4.0) upstream took settings bits 171-172, so the relay's is 173
    (0001); config_io.c now reads the settings through a pointer, so the
    relay_host / relay_port export lines use c-> (0001); the PSK Reporter
    and WSPR self-spot tasks keep upstream's heap settings and ask
    net_is_up() (0040); the FT8 controls line on the web page changed again
    and the 10-burst test button stays after "Call CQ" (0015). Upstream's
    new standing patch apply_cdc_acm_in_error_rearm.ps1 needs
    usb_host_cdc_acm 2.4.1 or later, so the NAS pin in main/idf_component.yml
    moved from 2.4.0 to 2.4.1 (the version upstream builds with); the other
    three pins stay. Compile-checked with 2.4.1;
  * (v2.3.0) upstream's FT8 roster took settings bits 169-170 (HamQTH login),
    so the relay's is 171, and the config export list gained them on the line
    where the NAS adds DIRTY_RELAY (0001). Its two new network fetches (LoTW
    activity list, Wavelog confirmations) ask net_is_up(), Ethernet or Wi-Fi,
    like the rest (0040);
  * (v2.2.1) upstream added a "re-call" list line to the FT8 controls on the
    web page, the same line where the NAS adds its hidden 10-burst test button
    (0015): a real conflict, so the kit's rebase stopped as it should. The
    button now sits after "Call CQ" in upstream's new line;
  * (v2.2.0) nothing stopped the series except git am, at 0049 (a README
    patch made on top of 0048): the series rebased onto v2.2.0 without
    conflicts, and the kit now does that by itself (above). Upstream's new CAT
    link-up waits (VN;, CW offset, FR;, GPS source) and its CAT-silence log are
    transport-independent, so they work over the NAS as well;
  * (v2.1.0) nothing stopped the series except git am: patches made on top of
    earlier ones carry README blobs that no longer exist once upstream's
    README changes, so the series was rebased onto v2.1.0 (it merged without
    conflicts). Upstream's TX refusals now use a red alert toast, and the
    NAS's "TX locked" refusals do the same (0053);
  * (v2.0.2) the README appendix (0041) follows upstream's new licence text
    (the MP3 decoder is now minimp3, in the tree); nothing else needed hand work;
  * (v2.0.0) /api/status keeps upstream's new rtty_mark_off next to the NAS's
    radio_link (0001); the refused-frequency check (0039) moved into upstream's
    renamed set_frequency_from(); upstream's sdio recovery script re-runs the
    other sdio patches with the running PowerShell, so it works with pwsh on
    the Mac (0044); RTTY transmit refuses while another device has the
    transmitter (0045). v1.24.1 also passes the
    flush task's settings snapshot as a pointer, so the relay's NVS writes use
    `snap->` - patch 0001;
  * the Radio source drawer section is id **58** (upstream took 54 for the
    web-radio player and 55 for CW practice in v1.24.1, 56 for Semi QSK in
    v1.24.2 and 57 for FT8/FT4 band hopping in v2.1.2), with its
    `_Static_assert` - patch 0005; Power off the radio is 59 (0049) and Power
    on the radio 60 (0050), N_DRAWER_SECTIONS **61**;
  * (v1.24.2) upstream's new standing patch
    apply_esp_hosted_sdio_copypayload_tolerant.ps1 edits the same allocation as
    the NAS's apply_esp_hosted_sdio_rx_copy_psram.ps1, which already drops the
    frame on failure; the NAS script now accepts either order and carries
    upstream's marker, so check_patches passes - patch 0004;
  * (v1.26.1) upstream removed dxcluster.c and rbn.c (the spots now come
    through spots.c, whose online checks already accept Ethernet or Wi-Fi);
    psk_rx.c's check still uses `net_is_up()`. The web page's bottom bar keeps
    upstream's new network-name-only layout and shows "Ethernet <ip>" while the
    W5500 base is in use, with speed and address in the tooltip - patch 0040;
  * (v1.26.1) the web page's Radio menu gained TX power and noise-reduction
    rows; "Radio source" stays right under "Switch to WSPR" - patch 0001;
  * (v1.22.0) upstream's new Scheduled events pane (spots.c, sched_modal.c)
    asks for any network, Ethernet or Wi-Fi - patch 0040;
  * (v1.23.1) upstream's new tcpip-stack guard (wifi_tcpip_stack_up(), for
    socket calls on a boot where Wi-Fi never starts) is also set by the
    Ethernet task, which starts the stack itself - patch 0040;
  * the web page's Radio menu keeps upstream's new five "Switch to ..." entries
    (Panadapter, FT8, FT4, JS8, WSPR) and adds the "Radio source" entry under
    them - patch 0001;
  * (v1.20.5) upstream sends every CAT command through its own `cat_tx()`; the
    network transport is a branch inside it, and upstream's raw-CAT door
    `cat_send_external_cmd()` checks for USB **or** network - patch 0001; the
    former KS keyer-speed patch became empty and was dropped;
  * (v1.20.5) the SNTP time is handed to a worker task with its microseconds
    (patch 0005); the 10-burst test button sits next to upstream's Skip button
    (patch 0015); the "TX locked" refusal sits after upstream's band guard (T48)
    (patch 0029); CMakeLists.txt keeps both upstream's configure-on-commit block
    and the -NAS version block.
  On v2.4.0 the host harnesses (`tools/run_harnesses.py`) give 70 passed, 18
  failed (17 do not build here, most because their gcc line has no -o and
  the runner cannot find the binary; rtty_auto fails when run), 6 skipped -
  the same as pristine upstream v2.4.0 in the same environment. (The runner
  stops with a UnicodeDecodeError when a harness prints non-UTF-8 bytes; it
  was run with lenient decoding for this count.);
  check_tx_guard, check_unattended_tx, check_dirty_bits, check_web and
  check_webui are clean, and check_docs gives upstream's own two warnings.
  Later patches: **0021** the version fallback, **0022** the front-page README
  (version, features, build steps), **0023-0024** the one project PDF,
  **0025** the Mac scripts' usage examples, **0026** the project PDF for v1.20.0-NAS,
  **0027** the Mac TCI bridge for WS / WSJT-X / JTDX and the relay's I/Q copy on TCP 7357,
  **0028** one transmitter at a time (the Tab5 is kept off while a TCI program is connected),
  **0029** the Tab5 shows "TX locked: Another Device has the transmitter" and refuses to key,
  **0030** the front-page README's feature list, **0031** the project PDF for v1.23.1-NAS,
  **0032** the README section on how the relay is found, the Mac's Python serial port and how TCI connects,
  **0033** the README title "QMX/QMX+ Panadapter Shared over the network",
  **0034** the setup picture on the README (docs/nas/qmx-nas-setup.png),
  **0035** the grey caption under the README's Version line,
  **0036** the heading that marks where the upstream documentation starts,
  **0037** the README's build steps for a new upstream release,
  **0038** the web page's Radio source window with Find NAS (POST/GET /api/relay/find),
  **0039** a frequency the radio refuses (e.g. 60 m on a QMX+ with 1_03_002) puts the display back and says so,
  **0040** wired Ethernet through the M5Stack W5500 PoE base on the M5-Bus, alongside Wi-Fi
  (net/eth_w5500.c; CONFIG_ETH_SPI_ETHERNET_W5500=y in sdkconfig and sdkconfig.defaults),
  **0041** the README appendix "Initial Setup of the QMX/QMX+ for use with the Tab5-Panadapter",
  **0042** the relay answers Find NAS from the address the query arrived on (a VPN client on the NAS no longer hides it),
  **0043** the README's table of what each upstream release changed for the NAS patches,
  **0044** upstream's sdio recovery script re-runs the other sdio patches with pwsh on the Mac,
  **0045** RTTY transmit refuses while another device has the transmitter,
  **0046** QMX Bridge, the native Mac app (tools/mac-bridge-app) with its
  DriverKit virtual USB serial port, /dev/cu.QMX-NAS,
  **0047** the relay's Remote Power-ON (FTDI cable + PC817 board across the VOL switch),
  **0048** and **0051** the setup picture with the power-on board and its wires,
  **0049** "Power off the radio" in the Tab5 drawer (PS0; after RX;),
  **0050** "Power on the radio" in the drawer: QMXR-PWR1 over UDP asks the relay to press the button,
  **0052** both on the web page's Misc menu and on /api/cmd,
  **0053** the "TX locked" refusals use upstream's red alert toast (v2.1.0),
  **0054** SSB transmit audio from the network to the radio's USB sound card (relay TCP 7357, `txaudio=1`; `txaudio_test.py`),
  **0055** the project PDF for the current release.
* `doc/` - the source of the project PDF (`project.md`, plus `port-status.txt`
  and `tab5-status.txt`) and its builder. After a new release is built and
  checked, rebuild the PDF from the folder it describes (needs python3 with
  reportlab):
  `python3 tools/nas-kit/doc/build_pdf.py ~/src/QMX-Panadapter-NAS`.
  The version, the change-history table and the code listings come from the
  folder itself; section 9 of `project.md` records what each upstream release
  changed and how the patches were adapted - add a row with each port.
  The builder also writes section 9 to `docs/nas/keeping-up-with-upstream.md`,
  which the README links to, because GitHub cannot open a PDF at a page;
  commit it together with the PDF.
* This folder is the only copy of the kit. The older patch series and the original
  work tree are archived in `~/src/.qmx-panadapter-archive/`; the script does not
  use them.

| Folder | What it holds |
|---|---|
| `~/src/QMX-Panadapter-NAS` | newest upstream release + the NAS patches - build, flash and test from here |
| `~/src/QMX-Panadapter-Shared` | the last version that was built **and tested** on the hardware |
| `~/src/.qmx-panadapter-archive` | every NAS/Shared folder that was replaced (nothing is deleted) |

```
bash make-qmx-panadapter-nas.sh                # newest release -> QMX-Panadapter-NAS
bash make-qmx-panadapter-nas.sh --status       # what NAS and Shared contain
cd ~/src/QMX-Panadapter-NAS && bash tools/mac-build-flash.sh
#   power the Tab5 off and on after flashing, then test: touch, NAS stream,
#   Radio source switch, web page live spectrum
bash make-qmx-panadapter-nas.sh --mark-tested  # it works: copy NAS -> Shared
```

Other options: `--ref vX.Y.Z` (a specific tag, branch or commit),
`--force` (rebuild although NAS is already on that release).

* **Shared only changes on `--mark-tested`.** A new upstream release that does
  not work on the hardware never replaces the one that does. (When the script
  is first run with no Shared folder, a release equal to `TESTED_BASE` in the
  script goes straight into Shared, since that is already tested code.)
* **When upstream changed the same code.** The patches are applied with git's
  3-way merge. If a patch still does not apply, the run stops with exit code 2,
  names the patch, and leaves NAS and Shared as they were; the failed attempt
  is kept in the archive. The patch then has to be redone on the new release.
* **When the NAS code changes.** Commit the change on the branch and export the
  series again, e.g. from `~/src/QMX-Panadapter-NAS`:
  `git format-patch --binary -o <kit>/patches <release-tag>..network-radio -- . ':(exclude)tools/nas-kit'`
  (move the old patch files out first). The exclude keeps the kit itself,
  which is committed on the same branch, out of the patches.
* Each tree holds `.qmx-nas-build` (release, upstream commit, patch-series
  checksum, build time) and, once tested, `.qmx-nas-tested`. Both are excluded
  from `git status`.
* Builds report the upstream release plus `-NAS`, e.g. `v2.1.0-NAS`.

Tested 2026-10-15 (cloud, against a copy of upstream): a fresh run on the current release
produced a tree identical to QMX-Panadapter-NAS (same git tree hash); a rebuild
with `--force`, `--mark-tested` and `--status` run from the copy inside
QMX-Panadapter-NAS (and `--status` from inside Shared) behave as above. On the
Mac, a series that did not apply to a new release stopped at the first patch
that failed, with NAS and Shared unchanged and the attempt kept in the archive.

## Publishing to GitHub

`push-to-github.sh` publishes both folders to
https://github.com/jpwatters/QMX-PanadapterShared:

```
bash push-to-github.sh
```

It clones the repository into `~/src/QMX-PanadapterShared` (or updates that
clone), puts a snapshot of the committed files of `QMX-Panadapter-NAS/` and
`QMX-Panadapter-Shared/` side by side (no `.git`, no build output), makes
`QMX-Panadapter-NAS/README.md` the front page with its links pointed into that
folder, commits only if something changed, and pushes. Run it again after each
new tested version.

Sign in first (`gh auth login`, or an SSH key with
`REPO_URL=git@github.com:jpwatters/QMX-PanadapterShared.git`).

**First upload timing out.** The first push is about 30 MB. If it fails with
HTTP 408, "Operation timed out" or "the remote end hung up", push it in pieces
of about 5 MB from the clone, then use the script as normal:

```
cd ~/src/QMX-PanadapterShared
git update-ref -d HEAD        # only if nothing has been pushed yet
git rm -r -q --cached .
n=0; batch=0
git ls-files -o -z | while IFS= read -r -d '' f; do
  git add -f -- "$f"
  batch=$((batch + $(stat -f%z "$f")))
  if [ $batch -gt 5000000 ]; then
    n=$((n+1)); git commit -q -m "Upload part $n" && git push -q -u origin main || { echo "push failed at part $n"; exit 1; }
    echo "pushed part $n"; batch=0
  fi
done
git add -A -f && git commit -q -m "Upload final part" ; git push -u origin main
```

