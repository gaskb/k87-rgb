"""Hardware-verified 87-key TKL physical layout and LED matrix map for Ziyoulang K87 (320F:50C3)."""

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
    """Build 87-key TKL layout using Ziyoulang K87's hardware-verified LED index map."""
    keys: list[KeyDef] = []

    # Row 0 (indices 0..15): Esc, F1..F12, PrtSc, ScrLk, Pause
    row0 = [
        ("ESC", "Esc", 0.0, 1.0, 0, "mod"),
        ("F1", "F1", 2.0, 1.0, 1, "func"),
        ("F2", "F2", 3.0, 1.0, 2, "func"),
        ("F3", "F3", 4.0, 1.0, 3, "func"),
        ("F4", "F4", 5.0, 1.0, 4, "func"),
        ("F5", "F5", 6.5, 1.0, 5, "func"),
        ("F6", "F6", 7.5, 1.0, 6, "func"),
        ("F7", "F7", 8.5, 1.0, 7, "func"),
        ("F8", "F8", 9.5, 1.0, 8, "func"),
        ("F9", "F9", 11.0, 1.0, 9, "func"),
        ("F10", "F10", 12.0, 1.0, 10, "func"),
        ("F11", "F11", 13.0, 1.0, 11, "func"),
        ("F12", "F12", 14.0, 1.0, 12, "func"),
        ("PRTSC", "PrtSc", 15.25, 1.0, 13, "nav"),
        ("SCRLK", "ScrLk", 16.25, 1.0, 14, "nav"),
        ("PAUSE", "Pause", 17.25, 1.0, 15, "nav"),
    ]
    for kid, lbl, x, w, led, grp in row0:
        keys.append(KeyDef(kid, lbl, 0, x, w, led, grp))

    # Row 1 (indices 16..31 + 62): \, 1..0, ', ì, Bksp, Ins, Home, PgUp(62)
    row1 = [
        ("GRAVE", "\\", 0.0, 1.0, 16, "num"),
        ("1", "1", 1.0, 1.0, 17, "num"),
        ("2", "2", 2.0, 1.0, 18, "num"),
        ("3", "3", 3.0, 1.0, 19, "num"),
        ("4", "4", 4.0, 1.0, 20, "num"),
        ("5", "5", 5.0, 1.0, 21, "num"),
        ("6", "6", 6.0, 1.0, 22, "num"),
        ("7", "7", 7.0, 1.0, 23, "num"),
        ("8", "8", 8.0, 1.0, 24, "num"),
        ("9", "9", 9.0, 1.0, 25, "num"),
        ("0", "0", 10.0, 1.0, 26, "num"),
        ("MINUS", "'", 11.0, 1.0, 27, "num"),
        ("EQUAL", "ì", 12.0, 1.0, 28, "num"),
        ("BKSP", "Backspace", 13.0, 2.0, 29, "mod"),
        ("INS", "Ins", 15.25, 1.0, 30, "nav"),
        ("HOME", "Home", 16.25, 1.0, 31, "nav"),
        ("PGUP", "PgUp", 17.25, 1.0, 62, "nav"),
    ]
    for kid, lbl, x, w, led, grp in row1:
        keys.append(KeyDef(kid, lbl, 1, x, w, led, grp))

    # Row 2 (indices 32..47 + 63): Tab, Q..P, è, +, ù, Del, End, PgDn(63)
    row2 = [
        ("TAB", "Tab", 0.0, 1.5, 32, "mod"),
        ("Q", "Q", 1.5, 1.0, 33, "alpha"),
        ("W", "W", 2.5, 1.0, 34, "wasd"),
        ("E", "E", 3.5, 1.0, 35, "alpha"),
        ("R", "R", 4.5, 1.0, 36, "alpha"),
        ("T", "T", 5.5, 1.0, 37, "alpha"),
        ("Y", "Y", 6.5, 1.0, 38, "alpha"),
        ("U", "U", 7.5, 1.0, 39, "alpha"),
        ("I", "I", 8.5, 1.0, 40, "alpha"),
        ("O", "O", 9.5, 1.0, 41, "alpha"),
        ("P", "P", 10.5, 1.0, 42, "alpha"),
        ("LBRACKET", "è", 11.5, 1.0, 43, "alpha"),
        ("RBRACKET", "+", 12.5, 1.0, 44, "alpha"),
        ("BSLASH", "ù", 13.5, 1.5, 45, "alpha"),
        ("DEL", "Del", 15.25, 1.0, 46, "nav"),
        ("END", "End", 16.25, 1.0, 47, "nav"),
        ("PGDN", "PgDn", 17.25, 1.0, 63, "nav"),
    ]
    for kid, lbl, x, w, led, grp in row2:
        keys.append(KeyDef(kid, lbl, 2, x, w, led, grp))

    # Row 3 (indices 48..60): Caps, A..L, ò, à, Enter
    row3 = [
        ("CAPS", "Caps", 0.0, 1.75, 48, "mod"),
        ("A", "A", 1.75, 1.0, 49, "wasd"),
        ("S", "S", 2.75, 1.0, 50, "wasd"),
        ("D", "D", 3.75, 1.0, 51, "wasd"),
        ("F", "F", 4.75, 1.0, 52, "alpha"),
        ("G", "G", 5.75, 1.0, 53, "alpha"),
        ("H", "H", 6.75, 1.0, 54, "alpha"),
        ("J", "J", 7.75, 1.0, 55, "alpha"),
        ("K", "K", 8.75, 1.0, 56, "alpha"),
        ("L", "L", 9.75, 1.0, 57, "alpha"),
        ("SEMICOLON", "ò", 10.75, 1.0, 58, "alpha"),
        ("QUOTE", "à", 11.75, 1.0, 59, "alpha"),
        ("ENTER", "Enter", 12.75, 2.25, 61, "mod"),
    ]
    for kid, lbl, x, w, led, grp in row3:
        keys.append(KeyDef(kid, lbl, 3, x, w, led, grp))

    # Row 4 (indices 64, 66..75, 77, 78): LShift(64), Z(66)..-(75), RShift(77), Up(78)
    row4 = [
        ("LSHIFT", "Shift", 0.0, 2.25, 64, "mod"),
        ("Z", "Z", 2.25, 1.0, 66, "alpha"),
        ("X", "X", 3.25, 1.0, 67, "alpha"),
        ("C", "C", 4.25, 1.0, 68, "alpha"),
        ("V", "V", 5.25, 1.0, 69, "alpha"),
        ("B", "B", 6.25, 1.0, 70, "alpha"),
        ("N", "N", 7.25, 1.0, 71, "alpha"),
        ("M", "M", 8.25, 1.0, 72, "alpha"),
        ("COMMA", ",", 9.25, 1.0, 73, "alpha"),
        ("DOT", ".", 10.25, 1.0, 74, "alpha"),
        ("SLASH", "-", 11.25, 1.0, 75, "alpha"),
        ("RSHIFT", "Shift", 12.25, 2.75, 77, "mod"),
        ("UP", "↑", 16.25, 1.0, 78, "arrow"),
    ]
    for kid, lbl, x, w, led, grp in row4:
        keys.append(KeyDef(kid, lbl, 4, x, w, led, grp))

    # Row 5 (indices 80..82, 85, 89..95): LCtrl, LWin, LAlt, Space(85), AltGr(89)..Right(95)
    row5 = [
        ("LCTRL", "Ctrl", 0.0, 1.25, 80, "mod"),
        ("LWIN", "Win", 1.25, 1.25, 81, "mod"),
        ("LALT", "Alt", 2.5, 1.25, 82, "mod"),
        ("SPACE", "Space", 3.75, 6.25, 85, "mod"),
        ("RALT", "AltGr", 10.0, 1.25, 89, "mod"),
        ("FN", "Fn", 11.25, 1.25, 90, "mod"),
        ("MENU", "Menu", 12.5, 1.25, 91, "mod"),
        ("RCTRL", "Ctrl", 13.75, 1.25, 92, "mod"),
        ("LEFT", "←", 15.25, 1.0, 93, "arrow"),
        ("DOWN", "↓", 16.25, 1.0, 94, "arrow"),
        ("RIGHT", "→", 17.25, 1.0, 95, "arrow"),
    ]
    for kid, lbl, x, w, led, grp in row5:
        keys.append(KeyDef(kid, lbl, 5, x, w, led, grp))

    return tuple(keys)


K87_TKL_LAYOUT: tuple[KeyDef, ...] = _build_default_k87_layout()
