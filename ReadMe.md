# Vial firmware for the Keebart Sofle Choc Pro

This repo only exists to run a GitHub Actions flow for building QMK-VIAL, cloned
from `git@github.com:vial-kb/vial-qmk.git`.

The build targets are keebio/iris_ce and keebart/sofle_choc_pro. 
Currently, I only really use this for the Sofle. 

It is a [QMK external userspace][userspace]: the firmware sources live in
vial-qmk, this repo only carries the build targets (`qmk.json`) and any keymaps
we want to override.

[userspace]: https://docs.qmk.fm/newbs_external_userspace

## How I use this

I make small changes to the keyboard on [vial.rocks](https://vial.rocks), 
then export the .vil file there and commit it here as a backup.

I also have most of the keymap encoded in keymap.c so that it will be mostly usable right after flashing.
(This is usually not up to date to the latest .vil file.)

Note that the full functionality of my keymap does not work on standard QMK-Vial with just the .vil file hot-loaded.
Reversely, just flashing the custom firmware is also not complete without the keymap. 
See [`init_vial/sofle/`](init_vial/sofle/) for the reasons why.

## The Sofle keymap

I never documented this separately, because it is very similar to my [Iris CE keymap].
It also follows my long article 
[A systematic approach for choosing a split ergo keymap for maximum transfer of muscle 
memory](https://medium.com/@willitheowl/key-mapping-ground-rules-and-examples-for-12-column-split-keyboards-c70f66566404).

![My Sofle as of 2026-December.jpg](My%20Sofle%20as%20of%202026-December.jpg)

Quick facts to know:
- it's made for use with German E1 as the "keyboard layout" in your operating system.
  Thankfully, both Windows and Linux agree on levels Base, Shift, and AltGr of this keymap,
  and it is also fully backward compatible with the plain German keymap. (Unlike US Ext Intl!)
- It has three main layers: Base, AltGr/Nav, and Fn.
- The AltGr/Nav layer has navigation keys mapped to the left hand's 5×3 letter area
  and additional characters on the number keys and the right-hand side.
- The Fn layer has Function keys F1 to F10 on the numbers, F11 and F12 below F1 and F2,
  then some macros and keyboard controls. There are intentionally no characters or frequently used
  functions mapped here to avoid rebooting the keyboard because of a typo.
- There is an additional character layer that takes the form of a "magic combining accent" key.
  It's implemented as a one-shot layer and triggers the most common accented characters like
  à, é, è, ñ, and ç. It also has the combining accents from the German keymap,
  so that any other accented character can also be produced. (For the rare case where it's needed.)

[Iris CE keymap]: https://github.com/matey-jack/qmk_userspace_iris_cozy_keymap/

## What the Actions workflow does

`.github/workflows/build.yml` runs on every push and can also be started by hand
(*Actions -> Build Vial firmware -> Run workflow*).

* **Build** — reuses QMK's own [`qmk_userspace_build.yml`][reusable] reusable
  workflow, pointed at `vial-kb/vial-qmk` (branch `vial`) instead of
  `qmk/qmk_firmware`. It compiles every target listed in `qmk.json` and uploads
  the binaries as a workflow artifact named **Firmware**. This happens on *all*
  branches, so a push to a feature branch gives you a downloadable `.uf2` from
  the run's summary page.
* **Release** — only on `main`. It downloads that artifact and publishes a
  GitHub release named after the build date, e.g. `2026.09.14`. A second build
  on the same day becomes `2026.09.14.2`, a third `2026.09.14.3`, and so on, so
  a release is never overwritten.

[reusable]: https://github.com/qmk/.github/blob/main/.github/workflows/qmk_userspace_build.yml

## Flashing

Download the `.uf2` from a release (or from a branch build's artifact), put the
board into bootloader mode, and copy the file onto the `RPI-RP2` drive that
appears. Both the Iris CE rev1 and the Sofle Choc Pro are RP2040-based, so
that is all there is to it.

## Build targets

`qmk.json` lists the build targets. Note that vial-qmk expects the **tuple** form
`["keyboard", "keymap"]` there. Current upstream QMK also accepts
`{"keyboard": ..., "keymap": ...}`, but vial-qmk's userspace schema predates
that and will reject it.

A keymap of our own lives in `keyboards/<keyboard>/keymaps/<name>/`, as
`{keymap.c,config.h,rules.mk,vial.json}`. QMK reads a userspace `config.h` only
from there, never from `keyboards/<keyboard>/`. A Vial keymap needs
`VIAL_ENABLE = yes` in `rules.mk`, its own `vial.json`, and a
`VIAL_KEYBOARD_UID` in `config.h`; start from the stock one in vial-qmk's
`keyboards/<keyboard>/keymaps/vial/`.

## Building locally

```sh
git clone --recurse-submodules https://github.com/vial-kb/vial-qmk
python3 -m pip install -r vial-qmk/requirements.txt qmk
qmk config user.qmk_home=$PWD/vial-qmk
qmk config user.overlay_dir=$PWD/qmk-vial-userspace-iris-ce
cd qmk-vial-userspace-iris-ce
qmk userspace-compile
```
