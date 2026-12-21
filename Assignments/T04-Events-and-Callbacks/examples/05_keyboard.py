"""
Example 05 - Keyboard Events
============================
page.on_keyboard_event fires for every key pressed anywhere in the app:

    def on_key(e: ft.KeyboardEvent):
        e.key      "A", "Enter", "Arrow Up", " ", "Escape", ...
        e.shift, e.ctrl, e.alt, e.meta     True if held down

    page.on_keyboard_event = on_key

Use it for shortcuts and games on desktop and web, and on phones/tablets
with a hardware keyboard. (The on-screen phone keyboard types into text
fields; it does not trigger shortcuts.)

Gotcha: the event ALSO fires while the user types in a TextField. Typing
"r" into the field below would reset the game, unless we ignore shortcuts
while the field has focus. Turn the guard off to see the problem.

Run it (click the window first so it has keyboard focus):
    flet run examples/05_keyboard.py
"""

import flet as ft

SIZE = 7  # the board is SIZE x SIZE cells
CELL = 40
MOVES = {
    "Arrow Up": (-1, 0), "W": (-1, 0),
    "Arrow Down": (1, 0), "S": (1, 0),
    "Arrow Left": (0, -1), "A": (0, -1),
    "Arrow Right": (0, 1), "D": (0, 1),
}
COLORS = [ft.Colors.DEEP_ORANGE, ft.Colors.TEAL, ft.Colors.INDIGO, ft.Colors.PINK]


def main(page: ft.Page):
    page.title = "Keyboard"
    page.padding = 16
    page.spacing = 12
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.scroll = ft.ScrollMode.AUTO
    if not page.web:
        page.window.width = 420
        page.window.height = 860

    # ---- The board: a grid of Containers we recolour --------------------------
    cells = [[ft.Container(width=CELL, height=CELL, border_radius=6, bgcolor=ft.Colors.BLUE_GREY_50) for _ in range(SIZE)] for _ in range(SIZE)]
    # tight=True: each Row is only as wide as its cells, so the page can centre the board
    board = ft.Column(spacing=4, controls=[ft.Row(spacing=4, tight=True, controls=row) for row in cells])

    row, col = SIZE // 2, SIZE // 2
    color_index = 0
    moves = 0

    def draw():
        for r in range(SIZE):
            for c in range(SIZE):
                cells[r][c].bgcolor = COLORS[color_index] if (r, c) == (row, col) else ft.Colors.BLUE_GREY_50
        moves_text.value = f"Moves: {moves}"

    # ---- Readouts -------------------------------------------------------------
    last_key = ft.Text("Press a key", font_family="monospace", size=13)
    moves_text = ft.Text()
    note = ft.Text("", color=ft.Colors.RED_700, size=12)

    # ---- Typing vs shortcuts --------------------------------------------------------
    typing = False
    message = ft.TextField(label="Type here: R, C, WASD should just type", width=340)
    guard = ft.Switch(label="Ignore shortcuts while typing", value=True)

    def started_typing(e):
        nonlocal typing
        typing = True

    def stopped_typing(e):
        nonlocal typing
        typing = False

    message.on_focus = started_typing
    message.on_blur = stopped_typing

    # ---- The keyboard handler ------------------------------------------------------
    def on_key(e: ft.KeyboardEvent):
        nonlocal row, col, color_index, moves
        held = [name for name, down in (("Shift", e.shift), ("Ctrl", e.ctrl), ("Alt", e.alt), ("Meta", e.meta)) if down]
        last_key.value = f"key={e.key!r}  held={held or 'nothing'}"
        note.value = ""

        if typing and guard.value:
            note.value = "(shortcut ignored: you're typing)"
        elif e.key in MOVES:
            dr, dc = MOVES[e.key]
            step = 3 if e.shift else 1  # Shift + arrow jumps further
            row = min(max(row + dr * step, 0), SIZE - 1)
            col = min(max(col + dc * step, 0), SIZE - 1)
            moves += 1
        elif e.key == "C":
            color_index = (color_index + 1) % len(COLORS)
        elif e.key == "R":
            row, col, moves = SIZE // 2, SIZE // 2, 0
        draw()
        page.update()

    page.on_keyboard_event = on_key

    page.appbar = ft.AppBar(title=ft.Text("Keyboard"))
    page.add(
        ft.Text("Arrows or WASD move · Shift jumps 3 · C colour · R reset", text_align=ft.TextAlign.CENTER),
        board,
        moves_text,
        ft.Container(
            padding=10,
            border_radius=8,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=last_key,
        ),
        message,
        guard,
        note,
    )
    draw()


if __name__ == "__main__":
    ft.run(main)
