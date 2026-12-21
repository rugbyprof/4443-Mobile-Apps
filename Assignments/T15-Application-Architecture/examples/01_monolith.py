"""
Example 01 - The Monolith: One File That Does Everything
========================================================
A working inventory manager, written the way most first versions are:
ONE component with the SQL, the rules, the parsing and the screen all
mixed together in its handlers. It works. Use it for a few minutes
before reading the code. Then try to answer:

  * The summary says "4 low". How many items show a Low badge? Why?
  * Edit Arduino Uno's unit cost to 4.35 and save. What does it show?
  * Where would you add a history of stock changes? (Count the places.)
  * How would you test "you can't issue more than you have" without
    clicking through the screen?
  * How would you keep the data in memory instead, for a demo?

Every answer is "it's tangled": the same rule written twice drifts
apart; a change touches many handlers; nothing can be tested or swapped
without the screen. Examples 02-07 untangle it, one layer at a time.
(The bugs are on purpose, and the README's table lists them all.)

Run it:
    flet run examples/01_monolith.py
"""

import sqlite3
from pathlib import Path

import flet as ft

DB = Path(__file__).resolve().parent / ".flet" / "storage" / "data" / "monolith.db"
DB.parent.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(DB, check_same_thread=False)
conn.row_factory = sqlite3.Row
conn.execute("""CREATE TABLE IF NOT EXISTS items (sku TEXT PRIMARY KEY, name TEXT, category TEXT,
                quantity INTEGER, reorder_level INTEGER, unit_cost_cents INTEGER)""")
if conn.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0:
    with conn:
        conn.executemany("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)", [
            ("ELC-101", "Arduino Uno", "Electronics", 8, 4, 2450),
            ("ELC-102", "Jumper wires (pack of 40)", "Electronics", 14, 5, 399),
            ("ELC-103", "Breadboard", "Electronics", 3, 4, 575),
            ("ELC-104", "Servo motor SG90", "Electronics", 20, 6, 225),
            ("PRT-201", "PLA filament, black 1 kg", "3D printing", 1, 3, 2199),
            ("PRT-202", "PLA filament, white 1 kg", "3D printing", 5, 3, 2199),
            ("SAF-301", "Safety glasses", "Safety", 11, 10, 499),
            ("SAF-302", "Ear defenders", "Safety", 4, 4, 1250),
            ("HRD-401", "M3 screws (box of 100)", "Hardware", 9, 2, 650),
            ("HRD-402", "Zip ties (bag of 50)", "Hardware", 0, 2, 300),
            ("TLS-501", "Hot glue sticks (pack of 30)", "Tools", 7, 3, 499),
        ])


@ft.component
def App():
    query, set_query = ft.use_state("")
    rows, set_rows = ft.use_state(lambda: conn.execute("SELECT * FROM items ORDER BY name").fetchall())
    open_sku, set_open_sku = ft.use_state(None)
    adding, set_adding = ft.use_state(False)
    form, set_form = ft.use_state({})
    error, set_error = ft.use_state("")
    amount, set_amount = ft.use_state("1")

    def reload(q=None):
        q = query if q is None else q
        set_rows(conn.execute("SELECT * FROM items WHERE name LIKE ? OR sku LIKE ? ORDER BY name",
                              (f"%{q}%", f"%{q}%")).fetchall())

    def snack(text):
        ft.context.page.show_dialog(ft.SnackBar(ft.Text(text)))

    # ---- add an item: parse, validate, insert, all here ----
    def save_new():
        sku = form.get("sku", "").strip().upper()
        if len(sku) != 7 or sku[3] != "-":
            set_error("SKU must look like ELC-101")
            return
        if not form.get("name", "").strip():
            set_error("Name is required")
            return
        try:
            qty = int(form.get("quantity") or 0)
            reorder = int(form.get("reorder") or 0)
            cost = int(round(float(form.get("cost") or 0) * 100))
        except ValueError:
            set_error("Numbers please")
            return
        try:
            with conn:
                conn.execute("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)",
                             (sku, form["name"].strip(), form.get("category", "Other"), qty, reorder, cost))
        except sqlite3.IntegrityError:
            set_error("That SKU exists")
            return
        set_adding(False)
        reload()
        snack(f"Added {sku}")

    # ---- the item dialog: receive, issue, edit, delete, all here ----
    def receive(sku):
        n = int(amount or 0)
        with conn:
            conn.execute("UPDATE items SET quantity = quantity + ? WHERE sku = ?", (n, sku))
        reload()
        snack(f"Received {n}")

    def issue(sku):
        n = int(amount or 0)
        qty = conn.execute("SELECT quantity FROM items WHERE sku = ?", (sku,)).fetchone()[0]
        if n > qty:
            snack(f"Only {qty} left")
            return
        with conn:
            conn.execute("UPDATE items SET quantity = quantity - ? WHERE sku = ?", (n, sku))
        reload()
        snack(f"Issued {n}")

    def save_edit(sku):
        try:
            cost = int(float(form.get("cost") or 0) * 100)       # (not quite the same as save_new...)
            reorder = int(form.get("reorder") or 0)
        except ValueError:
            set_error("Numbers please")
            return
        with conn:
            conn.execute("UPDATE items SET name = ?, reorder_level = ?, unit_cost_cents = ? WHERE sku = ?",
                         (form.get("name", ""), reorder, cost, sku))
        set_open_sku(None)
        reload()
        snack("Saved")

    def delete(sku):
        with conn:
            conn.execute("DELETE FROM items WHERE sku = ?", (sku,))
        set_open_sku(None)
        reload()
        snack(f"Deleted {sku}")

    def open_item(r):
        set_error("")
        set_amount("1")
        set_form({"name": r["name"], "reorder": str(r["reorder_level"]), "cost": str(r["unit_cost_cents"] / 100)})
        set_open_sku(r["sku"])

    current = next((r for r in rows if r["sku"] == open_sku), None)

    ft.use_dialog(ft.AlertDialog(
        title=ft.Text(f"{current['sku']} · {current['quantity']} in stock"),
        content=ft.Column(tight=True, width=320, controls=[
            ft.Row(controls=[
                ft.TextField(label="Qty", value=amount, width=76, dense=True,
                             on_change=lambda e: set_amount(e.control.value)),
                ft.FilledTonalButton("Receive", on_click=lambda e: receive(current["sku"])),
                ft.FilledTonalButton("Issue", on_click=lambda e: issue(current["sku"])),
            ]),
            ft.Divider(),
            ft.TextField(label="Name", value=form.get("name"), dense=True,
                         on_change=lambda e: set_form({**form, "name": e.control.value})),
            ft.TextField(label="Reorder at", value=form.get("reorder"), dense=True,
                         on_change=lambda e: set_form({**form, "reorder": e.control.value})),
            ft.TextField(label="Unit cost $", value=form.get("cost"), dense=True,
                         on_change=lambda e: set_form({**form, "cost": e.control.value})),
            ft.Text(error, color=ft.Colors.ERROR),
        ]),
        actions=[ft.TextButton("Delete", on_click=lambda e: delete(current["sku"])),
                 ft.TextButton("Close", on_click=lambda e: set_open_sku(None)),
                 ft.FilledButton("Save", on_click=lambda e: save_edit(current["sku"]))],
        on_dismiss=lambda e: set_open_sku(None),
    ) if current else None)

    ft.use_dialog(ft.AlertDialog(
        title=ft.Text("New item"),
        content=ft.Column(tight=True, width=320, controls=[
            ft.TextField(label=label, dense=True, on_change=lambda e, k=key: set_form({**form, k: e.control.value}))
            for key, label in [("sku", "SKU"), ("name", "Name"), ("category", "Category"),
                               ("quantity", "Quantity"), ("reorder", "Reorder at"), ("cost", "Unit cost $")]
        ] + [ft.Text(error, color=ft.Colors.ERROR)]),
        actions=[ft.TextButton("Cancel", on_click=lambda e: set_adding(False)),
                 ft.FilledButton("Save", on_click=lambda e: save_new())],
        on_dismiss=lambda e: set_adding(False),
    ) if adding else None)

    # ---- the totals, worked out right here ----
    all_rows = conn.execute("SELECT * FROM items").fetchall()
    total_value = sum(r["quantity"] * r["unit_cost_cents"] for r in all_rows)
    low_count = sum(1 for r in all_rows if r["quantity"] <= r["reorder_level"])

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Inventory (monolith)"), center_title=False),
        floating_action_button=ft.FloatingActionButton(
            icon=ft.Icons.ADD, on_click=lambda e: (set_form({}), set_error(""), set_adding(True))),
        scroll=ft.ScrollMode.AUTO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text(f"{len(all_rows)} items · ${total_value / 100:.2f} · {low_count} low",
                    theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
            ft.TextField(hint_text="Search", value=query, dense=True,
                         on_change=lambda e: (set_query(e.control.value), reload(e.control.value))),
            *[
                ft.ListTile(
                    title=ft.Text(r["name"]),
                    subtitle=ft.Text(f"{r['sku']} · {r['category']}"),
                    trailing=ft.Row(tight=True, controls=[
                        ft.Text("LOW", color=ft.Colors.ERROR, weight=ft.FontWeight.BOLD,
                                visible=r["quantity"] < r["reorder_level"]),
                        ft.Text(str(r["quantity"]), size=18),
                    ]),
                    on_click=lambda e, r=r: open_item(r),
                )
                for r in rows
            ],
        ],
    )


def main(page: ft.Page):
    page.title = "Inventory (monolith)"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
