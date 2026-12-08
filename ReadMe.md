# Vial firmware for the Keebart Sofle Choc Pro

A [QMK external userspace][userspace] for [vial-qmk](https://github.com/vial-kb/vial-qmk):
the firmware sources live there, this repo only carries the build targets (`qmk.json`), my
keymap, and a GitHub Actions flow that builds it.

[userspace]: https://docs.qmk.fm/newbs_external_userspace

## How I use this

I make small changes to the keyboard on [vial.rocks](https://vial.rocks), then export the
`.vil` file there and commit it here as a backup.

I also have most of the keymap encoded in `keymap.c`, so that the board is mostly usable right
after flashing. (This is usually not up to date with the latest `.vil` file.)

Note that the full functionality of my keymap does not work on standard Vial firmware with just
the `.vil` file loaded. Conversely, just flashing the custom firmware is also not complete without
the `.vil`. See [`init_vial/sofle/`](init_vial/sofle/) for the reasons why.

## The Sofle keymap

It is very similar to my [Iris CE keymap] and follows my article
[A systematic approach for choosing a split ergo keymap for maximum transfer of muscle
memory][systematic-blog].

![My Sofle as of 2026-December.jpg](My%20Sofle%20as%20of%202026-December.jpg)

Quick facts to know:
- It's made for use with German E1 as the "keyboard layout" in your operating system.
  Thankfully, both Windows and Linux agree on levels Base, Shift, and AltGr of this keymap,
  and it is also fully backward compatible with the plain German keymap. (Unlike US Ext Intl!)
- It has three main layers: Base, AltGr/Nav, and Fn.
- The AltGr/Nav layer has navigation keys on the left hand's 5×3 letter area
  and additional characters on the number keys and the right-hand side.
- The Fn layer has F1 to F12, some macros and keyboard controls. There are intentionally no
  characters or frequently used functions here, to avoid rebooting the keyboard because of a typo.
- A "magic combining accent" key opens a one-shot layer with the most common accented characters
  like à, é, è, ñ, and ç, plus combining accents to create any other accented character.

[Iris CE keymap]: https://github.com/matey-jack/qmk_userspace_iris_cozy_keymap/
[systematic-blog]: https://medium.com/@willitheowl/key-mapping-ground-rules-and-examples-for-12-column-split-keyboards-c70f66566404

## Building and flashing

`.github/workflows/build.yml` reuses QMK's [`qmk_userspace_build.yml`][reusable] workflow,
pointed at vial-qmk instead of `qmk/qmk_firmware`. Every branch build uploads the firmware as a
workflow artifact; builds on `main` also publish a dated GitHub release.

To flash, put the board into bootloader mode and copy the `.uf2` onto the `RPI-RP2` drive.

Tech note: vial-qmk only accepts the **tuple** form `["keyboard", "keymap"]` in `qmk.json`; its userspace
schema predates the object form that current upstream QMK also accepts.

[reusable]: https://github.com/qmk/.github/blob/main/.github/workflows/qmk_userspace_build.yml

To build locally:

```sh
git clone --recurse-submodules https://github.com/vial-kb/vial-qmk
python3 -m pip install -r vial-qmk/requirements.txt qmk
qmk config user.qmk_home=$PWD/vial-qmk
qmk config user.overlay_dir=$PWD/qmk-vial-userspace-sofle
cd qmk-vial-userspace-sofle
qmk userspace-compile
```
