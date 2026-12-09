# `cozy_de` on the Keebart Sofle Choc Pro

An almost pure Vial setup: nearly all of the keymap is Vial data in `cozy_de.vil`. 
This can be hot-loaded using <https://vial.rocks> and also directly modified there, without needing a reboot of the 
keyboard or building the firmware.

We still build a custom firmware for a few features listed below. (And since we have to build it, we'll define a basic 
redundant keymap there as well. This makes the freshly flashed keyboard usable enough to actually type 
<https://vial.rocks> into a browser. Image what trouble I had with this after unpacking my stock keyboard and not 
knowing which key was Enter!)

See the firmware source at
[`keyboards/keebart/sofle_choc_pro/keymaps/cozy_de/`](../../keyboards/keebart/sofle_choc_pro/keymaps/cozy_de/).

Edit `cozy_de.vil` in the Vial GUI or at <https://vial.rocks>, then *File → Save current layout*
back over this file.

## Where each feature lives, and why

**Only in the `.vil`:**

- **Macros, key overrides and QMK settings** (notably a 500 ms tapping term with permissive hold).
  Vial builds enable key overrides, combos, tap dance, Caps Word and QMK settings for every keymap
  (`builddefs/build_vial.mk`), so none of this needs compiling. That includes the Cozy Shift
  mapping of the number row and the ä/Tab chameleon key.
- **German keycodes.** The `DE_*` aliases resolve to US keycodes with `S()` or `ALGR()`, so the
  `.vil` can store them.
- **Split key overrides on `7`, `8`, `0` and `'`**, one for left Shift and one for right Shift.
  This works around the vial-qmk bug from
  [qmk_userspace_iris_cozy_keymap#14](https://github.com/matey-jack/qmk_userspace_iris_cozy_keymap/issues/14)
  in data alone.

**Only in the firmware:**

- **`BOTH_SHIFTS_TURNS_ON_CAPS_WORD`.** Vial has no runtime switch for it, and a
  `KC_LSFT + KC_RSFT` combo does not work.
- **Fewer RGB matrix effects**, so that cycling to the standard one is quick.
- **The stock Vial keyboard UID, unlock keys and layer count**, so that the `.vil` loads onto
  stock Vial firmware just as well as onto this build.
- **The Win+Tab key (`MC_WINT`).** The `.vil` stores it as `RGUI_T(KC_TAB)`; 
  the firmware's `process_record_user()` turns its tap into Win+Tab.
  On stock Vial firmware it taps a plain Tab.

**In both:**

- **The layers.** The `.vil` is the source of truth; `keymap.c` carries a copy as compiled-in
  defaults so the board is usable straight after flashing (see below). When the `.vil`'s layers
  change, `keymap.c` should follow. The bot comment on each PR lists the keys where they differ
  ([`scripts/keymap_vs_vil.py`](../../scripts/keymap_vs_vil.py); run it locally the same way).

Note that the firmware maps the macro-numbers to keys, but doesn't define what the macros do. 
It's a bit meaningless, but I left it in as a sort-of documentation.

## Flashing and loading

Each vial-qmk build gets a random EEPROM ID (`util/build_id.py`), so **flashing a new build resets
the board** to the compiled-in defaults: the layers from `keymap.c`, no macros, no key overrides,
default settings. Load the `.vil` again after every flash, on **both halves** of the board.

Load it in the Vial GUI or at <https://vial.rocks> (*File → Load saved layout*), or with
[`vitaly`](https://github.com/bskaplou/vitaly):

```sh
vitaly lock -u            # hold the two keys it marks until it says unlocked
vitaly load -f cozy_de.vil
```

Vial refuses to write macros while locked. The unlock keys are the two outer keys of the top row.

## Missing compared with the Iris CE `cozy_de`

The [Iris CE original](https://github.com/matey-jack/qmk_userspace_iris_cozy_keymap/tree/main/keyboards/keebio/iris_ce/keymaps/cozy_de)
can type every character this setup can. What this setup lacks, each a candidate for a
compiled-in customization:

- **The accent macros do not clear modifiers.** Shift on the é macro gives è, because ´ and `
  share a key on the German layout.
- **No `MX_VERS` key** to type out the firmware version.
- **No `ENABLE_RGB_MATRIX_KEY_GROUPS`**, which exists only in a QMK fork. (But I stopped using that on the Iris either, 
  since I don't keep my fork updated and somehow decided that I want to build with always the latest version of QMK.)
