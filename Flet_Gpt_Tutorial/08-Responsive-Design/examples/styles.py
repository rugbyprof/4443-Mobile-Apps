import flet as ft
from design_tokens import SPACE, RADIUS, TITLE, BODY, CAPTION

def heading(value, palette):
    return ft.Text(value, size=TITLE, weight=ft.FontWeight.BOLD, color=palette.text)

def body(value, palette):
    return ft.Text(value, size=BODY, color=palette.text)

def caption(value, palette):
    return ft.Text(value, size=CAPTION, color=palette.muted)

def card(content, palette, expand=None):
    return ft.Container(content=content, bgcolor=palette.card, padding=SPACE,
                        border_radius=RADIUS, expand=expand)

def apply_palette(page, palette):
    page.bgcolor = palette.surface
    page.padding = SPACE
