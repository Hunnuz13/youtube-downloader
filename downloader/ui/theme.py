"""Colours and fonts. Each colour is a (light mode, dark mode) pair."""

import customtkinter as ctk

MUTED = ("gray40", "gray62")
ERROR = ("#C62828", "#FF6B6B")
SUCCESS = ("#2E7D32", "#5FD38D")
BADGE = ("#3B8ED0", "#1F6AA5")

# Secondary buttons: outlined instead of filled.
OUTLINE = {"fg_color": "transparent", "border_width": 1,
           "text_color": ("gray10", "gray90"), "border_color": ("gray70", "gray35")}


def font(size: int, bold: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(size=size, weight="bold" if bold else "normal")
