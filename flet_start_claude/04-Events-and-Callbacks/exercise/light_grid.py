"""
Exercise 04 - Light Grid
========================
A puzzle game. Some tiles are lit. Tapping a tile flips it AND its four
neighbours (up, down, left, right). Goal: switch every light off.

    Part A  the game rules, as plain Python (no Flet)  -> check with --test
    Part B  the events: taps, long presses, keys, buttons

Run the self-test (Part A):
    python exercise/light_grid.py --test

Run the app (Part B):
    flet run exercise/light_grid.py

The file runs as it is: you'll see a dark board that does nothing yet.

Name(s): ______________________
"""

import random
import sys

import flet as ft

# ---- Constants (provided) --------------------------------------------------------
SIZES = [3, 4, 5]
START_SIZE = 4
SCRAMBLE_PRESSES = {3: 3, 4: 5, 5: 7}  # random presses used to make a puzzle
TILE_GAP = 8
ON_COLOR = ft.Colors.AMBER_400
OFF_COLOR = ft.Colors.BLUE_GREY_800
PEEK_COLOR = ft.Colors.CYAN_300
CURSOR_COLOR = ft.Colors.PINK_400

Grid = list[list[bool]]  # grid[row][col] is True when that light is ON


# ---- Part A: the game rules -------------------------------------------------------
def press(grid: Grid, row: int, col: int) -> Grid:
    """TODO A1: Return a NEW grid with (row, col) and its up/down/left/right
    neighbours flipped (True <-> False). Neighbours outside the grid are skipped.
    Do NOT change `grid` itself: copy it first (undo depends on this!)."""
    return [r[:] for r in grid]


def is_solved(grid: Grid) -> bool:
    """TODO A2: True when every light is off, otherwise False."""
    return None  # placeholder: replace with your code


def affected(size: int, row: int, col: int) -> list[tuple[int, int]]:
    """TODO A3: The (row, col) cells a press at (row, col) would flip, on a
    size x size board. Used by the long-press "peek". Example on 3x3:
    affected(3, 0, 0) -> [(0, 0), (1, 0), (0, 1)] in any order."""
    return []


# ---- Provided helpers ---------------------------------------------------------------
def new_puzzle(size: int, rng: random.Random = random) -> Grid:
    """Start from all-off and make random presses, so every puzzle is solvable."""
    grid = [[False] * size for _ in range(size)]
    for _ in range(100):  # (gives up if press/is_solved aren't written yet)
        grid = [[False] * size for _ in range(size)]
        cells = [(r, c) for r in range(size) for c in range(size)]
        for r, c in rng.sample(cells, SCRAMBLE_PRESSES[size]):
            grid = press(grid, r, c)
        if not is_solved(grid):
            break
    return grid


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _test():
    """Checks Part A. Run: python exercise/light_grid.py --test"""
    off3 = [[False] * 3 for _ in range(3)]
    checks = []

    g = press(off3, 1, 1)
    checks.append(("press centre makes a plus", g == [[False, True, False], [True, True, True], [False, True, False]]))
    g = press(off3, 0, 0)
    checks.append(("press corner flips 3 tiles", g == [[True, True, False], [True, False, False], [False, False, False]]))
    checks.append(("press does not change its input", off3 == [[False] * 3 for _ in range(3)] and press(off3, 1, 1) != off3))
    once = press(off3, 2, 1)
    checks.append(("pressing twice undoes it", once != off3 and press(once, 2, 1) == off3))
    checks.append(("is_solved: all off", is_solved(off3) is True))
    checks.append(("is_solved: one on", is_solved(press(off3, 0, 0)) is False))
    checks.append(("affected corner", sorted(affected(3, 0, 0)) == [(0, 0), (0, 1), (1, 0)]))
    checks.append(("affected centre", sorted(affected(3, 1, 1)) == [(0, 1), (1, 0), (1, 1), (1, 2), (2, 1)]))
    checks.append(("affected edge of 5x5", sorted(affected(5, 4, 2)) == [(3, 2), (4, 1), (4, 2), (4, 3)]))
    puzzle = new_puzzle(4, random.Random(7))
    checks.append(("new_puzzle is 4x4 with lights on", len(puzzle) == 4 and all(len(r) == 4 for r in puzzle) and any(any(r) for r in puzzle)))

    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    passed = sum(ok for _, ok in checks)
    print(f"\n{passed}/{len(checks)} passed")


# ---- Part B: the app ----------------------------------------------------------------
def main(page: ft.Page):
    page.title = "Light Grid"
    page.padding = 20
    page.spacing = 14
    page.theme_mode = ft.ThemeMode.LIGHT
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    if not page.web:
        page.window.width = 393
        page.window.height = 820

    # -- Data (the state of the game) --
    size = START_SIZE
    grid = new_puzzle(size)
    history: list[Grid] = []  # earlier grids, for undo
    moves = 0
    best: dict[int, int] = {}  # board size -> fewest moves this session
    cursor = (0, 0)  # keyboard position (row, col)
    peeking: list[tuple[int, int]] = []  # cells highlighted by a long press

    # -- Controls (provided) --
    tiles: list[list[ft.Container]] = []
    board = ft.Column(spacing=TILE_GAP)
    moves_text = ft.Text(size=18, weight=ft.FontWeight.W_500)
    best_text = ft.Text(color=ft.Colors.GREY_700)
    message = ft.Text(size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_700)
    undo_button = ft.OutlinedButton("Undo", icon=ft.Icons.UNDO)
    new_button = ft.FilledButton("New game", icon=ft.Icons.REFRESH)
    size_picker = ft.SegmentedButton(
        segments=[ft.Segment(value=str(s), label=ft.Text(f"{s}×{s}")) for s in SIZES],
        selected=[str(size)],
    )

    def build_board():
        """Provided: (re)create the tiles for the current size. Each tile sits in a
        GestureDetector whose data is its (row, col), and whose handlers are the
        functions below."""
        nonlocal tiles
        tile_px = (320 - TILE_GAP * (size - 1)) // size
        tiles = [[ft.Container(width=tile_px, height=tile_px, border_radius=10) for _ in range(size)] for _ in range(size)]
        board.controls = [
            ft.Row(
                spacing=TILE_GAP,
                tight=True,
                controls=[
                    ft.GestureDetector(
                        content=tiles[r][c],
                        data=(r, c),
                        mouse_cursor=ft.MouseCursor.CLICK,
                        on_tap=tile_tapped,
                        on_long_press_start=peek,
                        on_long_press_end=unpeek,
                    )
                    for c in range(size)
                ],
            )
            for r in range(size)
        ]

    def render():
        """Make the screen match the data. Every handler calls this at the end."""
        for r in range(size):
            for c in range(size):
                tiles[r][c].bgcolor = ON_COLOR if grid[r][c] else OFF_COLOR
        # TODO B1: finish render():
        #   - tiles in `peeking` get a PEEK_COLOR border (ft.Border.all(4, ...))
        #   - otherwise the tile at `cursor` gets a CURSOR_COLOR border (not once solved)
        #   - every other tile: border = None
        #   - moves_text: "Moves: N"
        #   - message: "Solved in N moves!" when solved, else ""   (use plural())
        #   - best_text: "Best 4×4: N moves", or "Best 4×4: none yet"
        #   - undo_button disabled when there's nothing to undo, or when solved
        page.update()

    # -- Actions --
    def do_press(r: int, c: int):
        """TODO B2: Ignore presses once solved. Otherwise: remember the current grid
        in `history`, press (r, c), add a move, and if that solved it, update
        `best` for this size. Then render()."""
        pass

    def undo(e=None):
        """TODO B3: Go back one move (restore the last grid from `history`)."""
        pass

    def new_game(e=None):
        """TODO B4: A new puzzle of the current size; clear history, moves, cursor."""
        pass

    # -- Event handlers --
    def tile_tapped(e):
        """TODO B5: Which tile? It's in e.control.data. Move the cursor there and press it."""
        pass

    def peek(e):
        """TODO B6: Long press started: highlight the cells this tile would flip."""
        pass

    def unpeek(e):
        """TODO B6: Long press ended: remove the highlight."""
        pass

    def change_size(e):
        """TODO B7: Read size_picker.selected, rebuild the board, start a new game."""
        pass

    def on_key(e: ft.KeyboardEvent):
        """TODO B8: Arrow keys move the cursor (stay on the board), Space or Enter
        presses the tile at the cursor, U undoes, N starts a new game."""
        pass

    # TODO B9: connect undo_button, new_button, size_picker and the keyboard to
    # their handlers.

    page.appbar = ft.AppBar(title=ft.Text("Light Grid"), center_title=True)
    page.add(
        ft.Text("Turn every light off. A tap flips a tile and its neighbours.", text_align=ft.TextAlign.CENTER),
        size_picker,
        board,
        moves_text,
        message,
        ft.Row([undo_button, new_button], alignment=ft.MainAxisAlignment.CENTER),
        best_text,
        ft.Text("Hold a tile to peek · arrows + Space to play · U undo · N new", size=12, color=ft.Colors.GREY_600),
    )
    build_board()
    render()


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
    else:
        ft.run(main)
