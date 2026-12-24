"""Standard 87-key TKL physical layout and EVision V2 LED index mapping."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class KeyDef:
    """Physical key definition with position (in key units) and firmware LED index."""

    key_id: str
    label: str
    row: int
    x: float
    width: float
    led_index: int
    group: str = "alpha"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _build_default_k87_layout() -> tuple[KeyDef, ...]:
    """Build standard ANSI 87-key TKL layout with EVision V2 column-major defaults."""
    keys: list[KeyDef] = []

    # Row 0: Function row (Esc, F1..F12, PrtSc, ScrLk, Pause)
    row0 = [
        ("ESC", "Esc", 0.0, 1.0, 0, "mod"),
        ("F1", "F1", 2.0, 1.0, 16, "func"),
        ("F2", "F2", 3.0, 1.0, 24, "func"),
        ("F3", "F3", 4.0, 1.0, 32, "func"),
        ("F4", "F4", 5.0, 1.0, 40, "func"),
        ("F5", "F5", 6.5, 1.0, 48, "func"),
        ("F6", "F6", 7.5, 1.0, 56, "func"),
        ("F7", "F7", 8.5, 1.0, 64, "func"),
        ("F8", "F8", 9.5, 1.0, 72, "func"),
        ("F9", "F9", 11.0, 1.0, 80, "func"),
        ("F10", "F10", 12.0, 1.0, 88, "func"),
        ("F11", "F11", 13.0, 1.0, 96, "func"),
        ("F12", "F12", 14.0, 1.0, 104, "func"),
        ("PRTSC", "PrtSc", 15.25, 1.0, 112, "nav"),
        ("SCRLK", "ScrLk", 16.25, 1.0, 120, "nav"),
        ("PAUSE", "Pause", 17.25, 1.0, 118, "nav"),
    ]
    for kid, lbl, x, w, led, grp in row0:
        keys.append(KeyDef(kid, lbl, 0, x, w, led, grp))

    # Row 1: Number row + Ins/Home/PgUp
    row1 = [
        ("GRAVE", "`", 0.0, 1.0, 1, "num"),
        ("1", "1", 1.0, 1.0, 9, "num"),
        ("2", "2", 2.0, 1.0, 17, "num"),
        ("3", "3", 3.0, 1.0, 25, "num"),
        ("4", "4", 4.0, 1.0, 33, "num"),
        ("5", "5", 5.0, 1.0, 41, "num"),
        ("6", "6", 6.0, 1.0, 49, "num"),
        ("7", "7", 7.0, 1.0, 57, "num"),
        ("8", "8", 8.0, 1.0, 65, "num"),
        ("9", "9", 9.0, 1.0, 73, "num"),
        ("0", "0", 10.0, 1.0, 81, "num"),
        ("MINUS", "-", 11.0, 1.0, 89, "num"),
        ("EQUAL", "=", 12.0, 1.0, 97, "num"),
        ("BKSP", "Backspace", 13.0, 2.0, 105, "mod"),
        ("INS", "Ins", 15.25, 1.0, 113, "nav"),
        ("HOME", "Home", 16.25, 1.0, 121, "nav"),
        ("PGUP", "PgUp", 17.25, 1.0, 115, "nav"),
    ]
    for kid, lbl, x, w, led, grp in row1:
        keys.append(KeyDef(kid, lbl, 1, x, w, led, grp))

    # Row 2: QWERTY row + Del/End/PgDn
    row2 = [
        ("TAB", "Tab", 0.0, 1.5, 2, "mod"),
        ("Q", "Q", 1.5, 1.0, 10, "alpha"),
        ("W", "W", 2.5, 1.0, 18, "wasd"),
        ("E", "E", 3.5, 1.0, 26, "alpha"),
        ("R", "R", 4.5, 1.0, 34, "alpha"),
        ("T", "T", 5.5, 1.0, 42, "alpha"),
        ("Y", "Y", 6.5, 1.0, 50, "alpha"),
        ("U", "U", 7.5, 1.0, 58, "alpha"),
        ("I", "I", 8.5, 1.0, 66, "alpha"),
        ("O", "O", 9.5, 1.0, 74, "alpha"),
        ("P", "P", 10.5, 1.0, 82, "alpha"),
        ("LBRACKET", "[", 11.5, 1.0, 90, "alpha"),
        ("RBRACKET", "]", 12.5, 1.0, 98, "alpha"),
        ("BSLASH", "\\", 13.5, 1.5, 106, "alpha"),
        ("DEL", "Del", 15.25, 1.0, 114, "nav"),
        ("END", "End", 16.25, 1.0, 122, "nav"),
        ("PGDN", "PgDn", 17.25, 1.0, 123, "nav"),
    ]
    for kid, lbl, x, w, led, grp in row2:
        keys.append(KeyDef(kid, lbl, 2, x, w, led, grp))

    # Row 3: Home row (ASDF...)
    row3 = [
        ("CAPS", "Caps", 0.0, 1.75, 3, "mod"),
        ("A", "A", 1.75, 1.0, 11, "wasd"),
        ("S", "S", 2.75, 1.0, 19, "wasd"),
        ("D", "D", 3.75, 1.0, 27, "wasd"),
        ("F", "F", 4.75, 1.0, 35, "alpha"),
        ("G", "G", 5.75, 1.0, 43, "alpha"),
        ("H", "H", 6.75, 1.0, 51, "alpha"),
        ("J", "J", 7.75, 1.0, 59, "alpha"),
        ("K", "K", 8.75, 1.0, 67, "alpha"),
        ("L", "L", 9.75, 1.0, 75, "alpha"),
        ("SEMICOLON", ";", 10.75, 1.0, 83, "alpha"),
        ("QUOTE", "'", 11.75, 1.0, 91, "alpha"),
        ("ENTER", "Enter", 12.75, 2.25, 107, "mod"),
    ]
    for kid, lbl, x, w, led, grp in row3:
        keys.append(KeyDef(kid, lbl, 3, x, w, led, grp))

    # Row 4: Shift row + Up arrow
    row4 = [
        ("LSHIFT", "Shift", 0.0, 2.25, 4, "mod"),
        ("Z", "Z", 2.25, 1.0, 20, "alpha"),
        ("X", "X", 3.25, 1.0, 28, "alpha"),
        ("C", "C", 4.25, 1.0, 36, "alpha"),
        ("V", "V", 5.25, 1.0, 44, "alpha"),
        ("B", "B", 6.25, 1.0, 52, "alpha"),
        ("N", "N", 7.25, 1.0, 60, "alpha"),
        ("M", "M", 8.25, 1.0, 68, "alpha"),
        ("COMMA", ",", 9.25, 1.0, 76, "alpha"),
        ("DOT", ".", 10.25, 1.0, 84, "alpha"),
        ("SLASH", "/", 11.25, 1.0, 92, "alpha"),
        ("RSHIFT", "Shift", 12.25, 2.75, 108, "mod"),
        ("UP", "↑", 16.25, 1.0, 116, "arrow"),
    ]
    for kid, lbl, x, w, led, grp in row4:
        keys.append(KeyDef(kid, lbl, 4, x, w, led, grp))

    # Row 5: Bottom row + Left/Down/Right arrows
    row5 = [
        ("LCTRL", "Ctrl", 0.0, 1.25, 5, "mod"),
        ("LWIN", "Win", 1.25, 1.25, 13, "mod"),
        ("LALT", "Alt", 2.5, 1.25, 21, "mod"),
        ("SPACE", "Space", 3.75, 6.25, 45, "mod"),
        ("RALT", "Alt", 10.0, 1.25, 77, "mod"),
        ("FN", "Fn", 11.25, 1.25, 85, "mod"),
        ("MENU", "Menu", 12.5, 1.25, 93, "mod"),
        ("RCTRL", "Ctrl", 13.75, 1.25, 101, "mod"),
        ("LEFT", "←", 15.25, 1.0, 109, "arrow"),
        ("DOWN", "↓", 16.25, 1.0, 117, "arrow"),
        ("RIGHT", "→", 17.25, 1.0, 125, "arrow"),
    ]
    for kid, lbl, x, w, led, grp in row5:
        keys.append(KeyDef(kid, lbl, 5, x, w, led, grp))

    return tuple(keys)


K87_TKL_LAYOUT: tuple[KeyDef, ...] = _build_default_k87_layout()
