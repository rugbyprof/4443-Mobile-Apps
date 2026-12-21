# Run from lesson root: python exercises/starter.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
import flet as ft
from design_tokens import LIGHT, DARK
from styles import heading, body, card, apply_palette

def main(page: ft.Page):
    page.title = 'Equipment checkout'
    counts = {'ESP32': 0, 'Arduino': 0, 'Raspberry Pi': 0}
    dark = False
    # TODO: implement shared checkout/return handler using control.data.
    # TODO: implement theme toggle without resetting counts.
    # TODO: implement render() with palette-aware cards and derived total.
    # TODO: disable return when count is zero; show text as well as color.
    apply_palette(page, LIGHT)
    page.theme_mode = ft.ThemeMode.LIGHT
    page.add(heading('Equipment checkout', LIGHT), body('Complete the TODOs.', LIGHT))

ft.run(main)
