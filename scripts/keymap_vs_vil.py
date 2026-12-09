#!/usr/bin/env python3
"""List the keys where the layers compiled into keymap.c differ from the
layers in a Vial .vil file.

Usage:
    keymap_vs_vil.py [<keymap.c> <file.vil>] [--out <file>]

With no paths it compares the Sofle's cozy_de keymap.c with
init_vial/sofle/cozy_de.vil. It prints a Markdown section (or writes it to
--out) and exits 0 if the layers match, 1 if they differ, and 2 if it
cannot read the files.

The two files spell keycodes differently: keymap.c uses current QMK names,
the DE_* aliases from keymap_german.h and its own #defines, while the .vil
uses Vial's names (often the pre-2022 long ones like KC_BSPACE). Both sides
are expanded and rewritten to one canonical spelling before comparing, so
`DE_SECT` and `LSFT(KC_3)` count as the same key, and so do
`MT(MOD_RGUI, KC_TAB)` and `RGUI_T(KC_TAB)`.

Layers the .vil has beyond those in keymap.c are compared against KC_TRNS,
which is what the firmware fills them with. Encoders are not compared.
"""
import argparse
import json
import re
import sys

DEFAULT_KEYMAP = "keyboards/keebart/sofle_choc_pro/keymaps/cozy_de/keymap.c"
DEFAULT_VIL = "init_vial/sofle/cozy_de.vil"

# Matrix position (row, col) of each LAYOUT_split_4x6_5 argument, in order,
# copied from keyboards/keebart/sofle_choc_pro/keyboard.json in vial-qmk.
LAYOUT_MATRIX = (
    [(0, c) for c in range(6)] + [(5, c) for c in range(5, -1, -1)]
    + [(1, c) for c in range(6)] + [(6, c) for c in range(5, -1, -1)]
    + [(2, c) for c in range(6)] + [(7, c) for c in range(5, -1, -1)]
    + [(3, c) for c in range(6)] + [(4, 5), (9, 5)] + [(8, c) for c in range(5, -1, -1)]
    + [(4, c) for c in range(5)] + [(9, c) for c in range(4, -1, -1)]
)
# How the LAYOUT arguments split into visual rows: (keys on the left half, keys on the right half).
LAYOUT_ROWS = [(6, 6), (6, 6), (6, 6), (7, 7), (5, 5)]

# keymap_german.h from vial-qmk, as name -> definition.
GERMAN = {
    "DE_CIRC": "KC_GRV", "DE_1": "KC_1", "DE_2": "KC_2", "DE_3": "KC_3", "DE_4": "KC_4",
    "DE_5": "KC_5", "DE_6": "KC_6", "DE_7": "KC_7", "DE_8": "KC_8", "DE_9": "KC_9",
    "DE_0": "KC_0", "DE_SS": "KC_MINS", "DE_ACUT": "KC_EQL", "DE_Q": "KC_Q", "DE_W": "KC_W",
    "DE_E": "KC_E", "DE_R": "KC_R", "DE_T": "KC_T", "DE_Z": "KC_Y", "DE_U": "KC_U",
    "DE_I": "KC_I", "DE_O": "KC_O", "DE_P": "KC_P", "DE_UDIA": "KC_LBRC", "DE_PLUS": "KC_RBRC",
    "DE_A": "KC_A", "DE_S": "KC_S", "DE_D": "KC_D", "DE_F": "KC_F", "DE_G": "KC_G",
    "DE_H": "KC_H", "DE_J": "KC_J", "DE_K": "KC_K", "DE_L": "KC_L", "DE_ODIA": "KC_SCLN",
    "DE_ADIA": "KC_QUOT", "DE_HASH": "KC_NUHS", "DE_LABK": "KC_NUBS", "DE_Y": "KC_Z",
    "DE_X": "KC_X", "DE_C": "KC_C", "DE_V": "KC_V", "DE_B": "KC_B", "DE_N": "KC_N",
    "DE_M": "KC_M", "DE_COMM": "KC_COMM", "DE_DOT": "KC_DOT", "DE_MINS": "KC_SLSH",
    "DE_DEG": "S(DE_CIRC)", "DE_EXLM": "S(DE_1)", "DE_DQUO": "S(DE_2)", "DE_SECT": "S(DE_3)",
    "DE_DLR": "S(DE_4)", "DE_PERC": "S(DE_5)", "DE_AMPR": "S(DE_6)", "DE_SLSH": "S(DE_7)",
    "DE_LPRN": "S(DE_8)", "DE_RPRN": "S(DE_9)", "DE_EQL": "S(DE_0)", "DE_QUES": "S(DE_SS)",
    "DE_GRV": "S(DE_ACUT)", "DE_ASTR": "S(DE_PLUS)", "DE_QUOT": "S(DE_HASH)",
    "DE_RABK": "S(DE_LABK)", "DE_SCLN": "S(DE_COMM)", "DE_COLN": "S(DE_DOT)",
    "DE_UNDS": "S(DE_MINS)", "DE_SUP2": "ALGR(DE_2)", "DE_SUP3": "ALGR(DE_3)",
    "DE_LCBR": "ALGR(DE_7)", "DE_LBRC": "ALGR(DE_8)", "DE_RBRC": "ALGR(DE_9)",
    "DE_RCBR": "ALGR(DE_0)", "DE_BSLS": "ALGR(DE_SS)", "DE_AT": "ALGR(DE_Q)",
    "DE_EURO": "ALGR(DE_E)", "DE_TILD": "ALGR(DE_PLUS)", "DE_PIPE": "ALGR(DE_LABK)",
    "DE_MICR": "ALGR(DE_M)",
}

# Other spellings of a keycode -> the one used for comparing. Covers Vial's
# long names and the QMK aliases likely to show up in either file.
ALIASES = {
    "KC_ESCAPE": "KC_ESC", "KC_BSPACE": "KC_BSPC", "KC_BACKSPACE": "KC_BSPC",
    "KC_ENTER": "KC_ENT", "KC_SPACE": "KC_SPC", "KC_DELETE": "KC_DEL", "KC_INSERT": "KC_INS",
    "KC_PGDOWN": "KC_PGDN", "KC_PAGE_DOWN": "KC_PGDN", "KC_PAGE_UP": "KC_PGUP",
    "KC_RIGHT": "KC_RGHT", "KC_CAPSLOCK": "KC_CAPS", "KC_CAPS_LOCK": "KC_CAPS",
    "KC_MINUS": "KC_MINS", "KC_EQUAL": "KC_EQL", "KC_LBRACKET": "KC_LBRC",
    "KC_LEFT_BRACKET": "KC_LBRC", "KC_RBRACKET": "KC_RBRC", "KC_RIGHT_BRACKET": "KC_RBRC",
    "KC_BSLASH": "KC_BSLS", "KC_BACKSLASH": "KC_BSLS", "KC_NONUS_HASH": "KC_NUHS",
    "KC_SCOLON": "KC_SCLN", "KC_SEMICOLON": "KC_SCLN", "KC_QUOTE": "KC_QUOT",
    "KC_GRAVE": "KC_GRV", "KC_COMMA": "KC_COMM", "KC_SLASH": "KC_SLSH",
    "KC_NONUS_BSLASH": "KC_NUBS", "KC_NONUS_BACKSLASH": "KC_NUBS",
    "KC_LCTRL": "KC_LCTL", "KC_LEFT_CTRL": "KC_LCTL", "KC_LSHIFT": "KC_LSFT",
    "KC_LEFT_SHIFT": "KC_LSFT", "KC_LEFT_ALT": "KC_LALT", "KC_LOPT": "KC_LALT",
    "KC_LEFT_GUI": "KC_LGUI", "KC_LCMD": "KC_LGUI", "KC_LWIN": "KC_LGUI",
    "KC_RCTRL": "KC_RCTL", "KC_RIGHT_CTRL": "KC_RCTL", "KC_RSHIFT": "KC_RSFT",
    "KC_RIGHT_SHIFT": "KC_RSFT", "KC_RIGHT_ALT": "KC_RALT", "KC_ALGR": "KC_RALT",
    "KC_ROPT": "KC_RALT", "KC_RIGHT_GUI": "KC_RGUI", "KC_RCMD": "KC_RGUI", "KC_RWIN": "KC_RGUI",
    "KC_TRANSPARENT": "KC_TRNS", "_______": "KC_TRNS", "XXXXXXX": "KC_NO",
    "KC_WH_U": "MS_WHLU", "KC_MS_WH_UP": "MS_WHLU", "KC_WH_D": "MS_WHLD",
    "KC_MS_WH_DOWN": "MS_WHLD", "KC_WH_L": "MS_WHLL", "KC_MS_WH_LEFT": "MS_WHLL",
    "KC_WH_R": "MS_WHLR", "KC_MS_WH_RIGHT": "MS_WHLR",
    "KC_MS_U": "MS_UP", "KC_MS_UP": "MS_UP", "KC_MS_D": "MS_DOWN", "KC_MS_DOWN": "MS_DOWN",
    "KC_MS_L": "MS_LEFT", "KC_MS_LEFT": "MS_LEFT", "KC_MS_R": "MS_RGHT", "KC_MS_RIGHT": "MS_RGHT",
    "KC_BTN1": "MS_BTN1", "KC_MS_BTN1": "MS_BTN1", "KC_BTN2": "MS_BTN2", "KC_MS_BTN2": "MS_BTN2",
    "KC_BTN3": "MS_BTN3", "KC_MS_BTN3": "MS_BTN3",
    "KC_AUDIO_MUTE": "KC_MUTE", "KC__MUTE": "KC_MUTE", "KC_AUDIO_VOL_UP": "KC_VOLU",
    "KC__VOLUP": "KC_VOLU", "KC_AUDIO_VOL_DOWN": "KC_VOLD", "KC__VOLDOWN": "KC_VOLD",
    "KC_MEDIA_PLAY_PAUSE": "KC_MPLY", "KC_MEDIA_STOP": "KC_MSTP",
    "KC_MEDIA_PREV_TRACK": "KC_MPRV", "KC_MEDIA_NEXT_TRACK": "KC_MNXT",
    "QK_CAPS_WORD_TOGGLE": "CW_TOGG", "QK_CLEAR_EEPROM": "EE_CLR", "QK_BOOTLOADER": "QK_BOOT",
    "RESET": "QK_BOOT",
}

# Modifier-wrapping functions -> the modifiers they add.
MOD_FUNCS = {
    "S": {"LSFT"}, "LSFT": {"LSFT"}, "RSFT": {"RSFT"},
    "C": {"LCTL"}, "LCTL": {"LCTL"}, "RCTL": {"RCTL"},
    "A": {"LALT"}, "LALT": {"LALT"}, "LOPT": {"LALT"},
    "ALGR": {"RALT"}, "RALT": {"RALT"}, "ROPT": {"RALT"},
    "G": {"LGUI"}, "LGUI": {"LGUI"}, "LCMD": {"LGUI"}, "LWIN": {"LGUI"},
    "RGUI": {"RGUI"}, "RCMD": {"RGUI"}, "RWIN": {"RGUI"},
    "LCG": {"LCTL", "LGUI"}, "SGUI": {"LSFT", "LGUI"}, "SCMD": {"LSFT", "LGUI"},
    "SWIN": {"LSFT", "LGUI"}, "LSG": {"LSFT", "LGUI"}, "LCA": {"LCTL", "LALT"},
    "LSA": {"LSFT", "LALT"}, "LCS": {"LCTL", "LSFT"}, "LAG": {"LALT", "LGUI"},
    "RCS": {"RCTL", "RSFT"}, "RSA": {"RSFT", "RALT"}, "RCG": {"RCTL", "RGUI"},
    "MEH": {"LCTL", "LSFT", "LALT"}, "HYPR": {"LCTL", "LSFT", "LALT", "LGUI"},
}
MOD_ORDER = ["LCTL", "LSFT", "LALT", "LGUI", "RCTL", "RSFT", "RALT", "RGUI"]


# --- parsing expressions like `LT(L_FN, S(KC_TAB))` into (name, [args]) trees ---

def split_top_level(text):
    """Split at commas that are not inside parentheses."""
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(text[start:i].strip())
            start = i + 1
    tail = text[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def parse(text):
    text = text.strip()
    m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)", text, re.S)
    if m:
        return (m.group(1), [parse(a) for a in split_top_level(m.group(2))])
    return (text, None)


# --- canonical form ---

def expand(node, defines):
    """Replace #define'd names until only real keycodes and functions remain."""
    name, args = node
    seen = set()
    while args is None and name in defines and name not in seen:
        seen.add(name)
        name, args = parse(defines[name])
    if args is None:
        return (name, None)
    return (name, [expand(a, defines) for a in args])


def mods_text(mods):
    return "|".join("MOD_" + m for m in MOD_ORDER if m in mods)


def parse_mod_mask(node):
    """`MOD_LSFT | MOD_LCTL` -> {"LSFT", "LCTL"}"""
    name, _ = node
    return {part.strip().removeprefix("MOD_") for part in name.split("|")}


def canon(node):
    """Return the comparable spelling of a keycode tree."""
    name, args = node
    if args is None:
        if re.fullmatch(r"M\d+", name):
            return f"QK_MACRO_{name[1:]}"
        m = re.fullmatch(r"QK_MACRO_(\d+)|MACRO(\d+)", name)
        if m:
            return f"QK_MACRO_{int(m.group(1) or m.group(2))}"
        return ALIASES.get(name, name)

    # Modifier wrappers, possibly nested: S(ALGR(KC_7)) == RALT(LSFT(KC_7)).
    if name in MOD_FUNCS:
        mods = set(MOD_FUNCS[name])
        inner = args[0]
        while inner[1] is not None and inner[0] in MOD_FUNCS:
            mods |= MOD_FUNCS[inner[0]]
            inner = inner[1][0]
        base = canon(inner)
        for m in reversed([m for m in MOD_ORDER if m in mods]):
            base = f"{m}({base})"
        return base

    # LT2(KC_Z) -> LT(2, KC_Z)
    m = re.fullmatch(r"LT(\d+)", name)
    if m:
        return f"LT({m.group(1)}, {canon(args[0])})"
    # RGUI_T(KC_TAB) -> MT(MOD_RGUI, KC_TAB)
    m = re.fullmatch(r"([A-Z]+)_T", name)
    if m and m.group(1) in MOD_FUNCS:
        return f"MT({mods_text(MOD_FUNCS[m.group(1)])}, {canon(args[0])})"
    if name == "MT":
        return f"MT({mods_text(parse_mod_mask(args[0]))}, {canon(args[1])})"
    if name in ("OSM", "OSM_MODS"):
        return f"OSM({mods_text(parse_mod_mask(args[0]))})"
    return f"{name}({', '.join(canon(a) for a in args)})"


# --- reading the two files ---

def fail(message):
    print(f"keymap_vs_vil.py: {message}", file=sys.stderr)
    sys.exit(2)


def strip_c_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def read_keymap_c(path):
    """Return ({matrix position -> raw keycode text} per layer, defines)."""
    src = strip_c_comments(open(path).read())

    defines = dict(GERMAN)
    for m in re.finditer(r"^\s*#define\s+([A-Za-z_]\w*)[ \t]+(.+?)\s*$", src, re.M):
        defines[m.group(1)] = m.group(2)

    m = re.search(r"enum\s+layer_names\s*\{(.*?)\}", src, re.S)
    if m:
        for i, entry in enumerate(split_top_level(m.group(1))):
            defines[entry.split("=")[0].strip()] = str(i)

    body = re.search(r"keymaps\s*\[\s*\]\s*\[[^\]]*\]\s*\[[^\]]*\]\s*=\s*\{", src)
    if not body:
        fail(f"{path}: no keymaps[][][] array found")
    layers = {}
    for m in re.finditer(r"\[\s*(\w+)\s*\]\s*=\s*LAYOUT\w*\s*\(", src[body.end():]):
        start = body.end() + m.end()
        depth, i = 1, start
        while depth:
            depth += {"(": 1, ")": -1}.get(src[i], 0)
            i += 1
        keys = split_top_level(src[start:i - 1])
        if len(keys) != len(LAYOUT_MATRIX):
            fail(f"{path}: layer {m.group(1)} has {len(keys)} keys, expected {len(LAYOUT_MATRIX)}")
        index = int(defines.get(m.group(1), m.group(1)))
        layers[index] = dict(zip(LAYOUT_MATRIX, keys))
    return layers, defines


def read_vil(path):
    with open(path) as f:
        vil = json.load(f)
    return [
        {(r, c): str(key) for r, row in enumerate(layer) for c, key in enumerate(row)}
        for layer in vil["layout"]
    ]


def describe_position(pos):
    """(2, 1) -> 'row 2, left 2' (rows and keys counted from 0 / 1, left to right)."""
    i = LAYOUT_MATRIX.index(pos)
    for row, (left, right) in enumerate(LAYOUT_ROWS):
        if i < left:
            return f"row {row}, left {i + 1}"
        if i < left + right:
            return f"row {row}, right {i - left + 1}"
        i -= left + right
    return str(pos)


def compare(keymap_path, vil_path):
    c_layers, defines = read_keymap_c(keymap_path)
    vil_layers = read_vil(vil_path)
    layer_names = {int(v): k for k, v in defines.items() if v.isdigit() and k.startswith("L_")}

    rows = []
    for layer in range(max(len(vil_layers), max(c_layers) + 1)):
        c_keys = c_layers.get(layer, {})
        vil_keys = vil_layers[layer] if layer < len(vil_layers) else {}
        for pos in LAYOUT_MATRIX:
            c_raw = c_keys.get(pos, "KC_TRNS")
            vil_raw = vil_keys.get(pos, "KC_TRNS")
            if canon(expand(parse(c_raw), defines)) != canon(parse(vil_raw)):
                name = layer_names.get(layer)
                label = f"{layer} `{name}`" if name else str(layer)
                rows.append((label, describe_position(pos), c_raw, vil_raw))
    return rows


def render(rows, keymap_path, vil_path):
    lines = ["## `keymap.c` vs `.vil`", "",
             f"Comparing the layers of `{keymap_path}` with `{vil_path}`.", ""]
    if not rows:
        lines.append("The layers match.")
    else:
        lines += [f"{len(rows)} key(s) differ:", "",
                  "| Layer | Key | `keymap.c` | `.vil` |", "|---|---|---|---|"]
        for layer, key, c_raw, vil_raw in rows:
            lines.append(f"| {layer} | {key} | `{c_raw}` | `{vil_raw}` |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("keymap", nargs="?", default=DEFAULT_KEYMAP, help="keymap.c to read")
    parser.add_argument("vil", nargs="?", default=DEFAULT_VIL, help=".vil file to read")
    parser.add_argument("--out", help="write the Markdown here instead of to stdout")
    args = parser.parse_args()

    try:
        rows = compare(args.keymap, args.vil)
    except (OSError, ValueError, KeyError) as e:
        fail(e)
    text = render(rows, args.keymap, args.vil)
    if args.out:
        with open(args.out, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    sys.exit(1 if rows else 0)


if __name__ == "__main__":
    main()
