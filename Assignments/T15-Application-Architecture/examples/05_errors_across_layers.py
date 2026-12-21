"""
Example 05 - Follow an Error Through the Layers
===============================================
Fill in a form (or tap a preset), press Save, and the card below shows
the trip your input took:

    Screen      -> Forms         -> Service       -> Repository
    (the text)     "a number?"      "allowed?"       "saved?"
                                                         |
    Shown       <- View model    <-------- an error comes back up

Each layer STOPS the problems it's responsible for, and only those:

    Forms        text that isn't a number, a blank name, a badly shaped SKU
    Service      broken rules: issue 0, issue more than there is, an unknown SKU
    Repository   storage trouble: a used SKU (sqlite3.IntegrityError),
                 a read-only database (sqlite3.OperationalError)

The repository never lets a sqlite3 error out. It TRANSLATES it into an
InventoryError (DuplicateSku, StorageError), so nothing above it needs
to know SQLite exists. The view model catches every InventoryError and
turns it into an Outcome. The screen only ever sees an Outcome.

How the trace is made: two SPIES (wrappers, like Example 03's
LoggingRepository) sit around the service and the repository and
write down each call and each exception that passes. The real
InventoryState runs unchanged in the middle.

Run it:
    flet run examples/05_errors_across_layers.py
"""

from dataclasses import dataclass

import flet as ft

from inventory.models import ISSUE
from inventory.sample import seed
from inventory.service import InventoryService
from inventory.sqlite_repository import SqliteRepository
from inventory.state import InventoryState


class DemoSqliteRepository(SqliteRepository):
    """The real SQLite repository, plus a switch that makes every write fail for real."""

    def set_read_only(self, on: bool):
        with self._lock:
            self._conn.execute(f"PRAGMA query_only = {'ON' if on else 'OFF'}")


@dataclass
class Call:
    layer: str            # "service" or "repository"
    name: str
    args: tuple
    error: Exception | None = None


SERVICE_READS = {"items", "item", "categories", "history", "summary", "low_stock"}


class Spy:
    """Wraps any object: each method call (and any exception) is added to `log`."""

    def __init__(self, inner, layer: str, log: list, only_if=lambda name: True):
        self._inner, self._layer, self._log, self._only_if = inner, layer, log, only_if

    def __getattr__(self, name):
        method = getattr(self._inner, name)
        if not callable(method) or not self._only_if(name):
            return method

        def spied(*args):
            call = Call(self._layer, name, args)
            self._log.append(call)
            try:
                return method(*args)
            except Exception as e:
                call.error = e
                raise

        return spied


def build():
    """Composition root, with spies plugged in between the layers."""
    log: list[Call] = []
    watching = [False]                                  # only log repository calls made by a command
    repo = DemoSqliteRepository(":memory:")
    seed(InventoryService(repo))
    service = InventoryService(Spy(repo, "repository", log, only_if=lambda n: watching[0]))

    class CommandSpy(Spy):                              # logs commands, and switches the repo spy on
        def __getattr__(self, name):
            spied = super().__getattr__(name)
            if name in SERVICE_READS or not callable(spied):
                return spied

            def run(*args):
                watching[0] = True
                try:
                    return spied(*args)
                finally:
                    watching[0] = False

            return run

    state = InventoryState(CommandSpy(service, "service", log, only_if=lambda n: n not in SERVICE_READS))
    return state, repo, log


# ---------------------------------------------------------------------------
# The two forms and their presets
# ---------------------------------------------------------------------------
FORMS = {
    "issue": {
        "fields": [("sku", "SKU"), ("quantity", "How many"), ("note", "Note")],
        "presets": {
            "Works": {"sku": "ELC-101", "quantity": "2", "note": "Robotics club"},
            "Not a number": {"sku": "ELC-101", "quantity": "two", "note": ""},
            "Zero": {"sku": "ELC-101", "quantity": "0", "note": ""},
            "Too many": {"sku": "ELC-101", "quantity": "50", "note": ""},
            "Unknown SKU": {"sku": "XYZ-999", "quantity": "1", "note": ""},
        },
    },
    "create": {
        "fields": [("sku", "SKU"), ("name", "Name"), ("category", "Category"), ("quantity", "Starting stock")],
        "presets": {
            "Works": {"sku": "TLS-502", "name": "Soldering iron", "category": "Tools", "quantity": "2"},
            "Blank": {"sku": "", "name": "", "category": "", "quantity": ""},
            "Typos": {"sku": "TLS502", "name": "Solder", "category": "Tools", "quantity": "lots"},
            "Used SKU": {"sku": "ELC-101", "name": "Arduino Nano", "category": "Electronics", "quantity": "1"},
        },
    },
}


def short(value) -> str:
    return getattr(value, "sku", None) or repr(value)


def trace(log: list[Call], outcome, labels: dict) -> list[tuple[str, str, str]]:
    """Turn the spies' notes into rows: (layer, status, words). status: ok, stop, up, skip."""
    commands = [c for c in log if c.layer == "service"]
    repo_calls = [c for c in log if c.layer == "repository"]
    rows = [("Screen", "ok", "Save pressed: the text went to the view model")]

    if not commands:
        rows.append(("Forms", "stop", f"{len(outcome.errors)} problem(s) in the text: nothing was sent on"))
        rows.append(("Service", "skip", "not called"))
        rows.append(("Repository", "skip", "not called"))
    else:
        command = commands[0]
        rows.append(("Forms", "ok", f"text parsed, then {command.name}({', '.join(map(short, command.args))})"))
        from_repo = next((c for c in repo_calls if c.error), None)
        if command.error is None:
            rows.append(("Service", "ok", "every rule passed"))
        elif from_repo:
            rows.append(("Service", "up", f"didn't catch {type(command.error).__name__}: passed it up"))
        else:
            rows.append(("Service", "stop", f"raised {type(command.error).__name__}"))
        if not repo_calls:
            rows.append(("Repository", "skip", "not called: the service stopped first"))
        else:
            calls = " · ".join(f"{c.name}({short(c.args[0])}) {'✗' if c.error else '✓'}" for c in repo_calls)
            if from_repo:
                cause = from_repo.error.__cause__
                origin = f"{type(cause).__module__}.{type(cause).__name__}" if cause else "?"
                rows.append(("Repository", "stop", f"{calls}\n{origin} → {type(from_repo.error).__name__}"))
            else:
                rows.append(("Repository", "ok", calls))

    if outcome.ok:
        rows.append(("View model", "ok", f"Outcome(message={outcome.message!r})"))
        rows.append(("Shown", "ok", "a SnackBar, and the list refreshed"))
    else:
        rows.append(("View model", "up", f"Outcome(errors={outcome.errors!r})"))
        where = [f"under {labels[k]}" if k in labels else "below the form" for k in outcome.errors]
        rows.append(("Shown", "up", ", ".join(dict.fromkeys(where))))
    return rows


LOOK = {
    "ok": (ft.Icons.CHECK_CIRCLE, ft.Colors.PRIMARY),
    "stop": (ft.Icons.BLOCK, ft.Colors.ERROR),
    "up": (ft.Icons.ARROW_UPWARD, ft.Colors.TERTIARY),
    "skip": (ft.Icons.RADIO_BUTTON_UNCHECKED, ft.Colors.OUTLINE),
}


def trace_card(rows) -> ft.Control:
    def row(layer, status, words):
        icon, color = LOOK[status]
        return ft.Row(vertical_alignment=ft.CrossAxisAlignment.START, controls=[
            ft.Icon(icon, color=color, size=20),
            ft.Text(layer, width=84, weight=ft.FontWeight.W_500,
                    color=ft.Colors.OUTLINE if status == "skip" else None),
            ft.Text(words, size=12, expand=True, selectable=True,
                    color=ft.Colors.OUTLINE if status == "skip" else ft.Colors.ON_SURFACE_VARIANT),
        ])

    return ft.Card(content=ft.Container(padding=14, content=ft.Column(spacing=10, controls=[
        ft.Text("The trip", theme_style=ft.TextThemeStyle.TITLE_SMALL),
        *[row(*r) for r in rows],
    ])))


@ft.component
def App():
    state, repo, log = ft.use_memo(build, [])
    mode, set_mode = ft.use_state("issue")
    fields, set_fields = ft.use_state(FORMS["issue"]["presets"]["Works"])
    errors, set_errors = ft.use_state({})
    rows, set_rows = ft.use_state([])
    read_only, set_read_only = ft.use_state(False)

    def choose_mode(new):
        set_mode(new)
        set_fields(FORMS[new]["presets"]["Works"])
        set_errors({})
        set_rows([])

    def preset(values):
        set_fields(values)
        set_errors({})

    def toggle_storage(on):
        repo.set_read_only(on)
        set_read_only(on)

    def save():
        log.clear()
        if mode == "issue":
            outcome = state.move(fields["sku"], ISSUE, fields["quantity"], fields["note"])
        else:
            outcome = state.create({**fields, "reorder_level": "", "unit_cost": ""})
        set_errors(outcome.errors)
        set_rows(trace(log, outcome, dict(FORMS[mode]["fields"])))
        if outcome.ok:
            ft.context.page.show_dialog(ft.SnackBar(ft.Text(outcome.message), behavior=ft.SnackBarBehavior.FLOATING))

    def field(name, label):
        return ft.TextField(label=label, value=fields.get(name, ""), dense=True, error=errors.get(name),
                            on_change=lambda e: set_fields({**fields, name: e.control.value}))

    form = FORMS[mode]
    stock = {i.sku: i.quantity for i in state.items}
    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(title=ft.Text("Errors across layers"), center_title=False),
        controls=[ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.SegmentedButton(
                selected=[mode],
                segments=[ft.Segment(value="issue", label=ft.Text("Issue stock")),
                          ft.Segment(value="create", label=ft.Text("New item"))],
                on_change=lambda e: choose_mode(e.control.selected[0]),
            ),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                ft.Chip(label=ft.Text(name), on_click=lambda e, v=values: preset(v))
                for name, values in form["presets"].items()
            ]),
            *[field(name, label) for name, label in form["fields"]],
            ft.Text(errors.get("form", ""), color=ft.Colors.ERROR, visible="form" in errors),
            ft.Row(controls=[
                ft.Switch(label="Storage read-only", value=read_only,
                          on_change=lambda e: toggle_storage(e.control.value)),
                ft.Container(expand=True),
                ft.FilledButton("Save", icon=ft.Icons.SEND, on_click=lambda e: save()),
            ]),
            ft.Text(f"In stock: ELC-101 Arduino Uno × {stock.get('ELC-101', 0)}   ·   {len(stock)} items",
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            trace_card(rows) if rows else ft.Text("Press Save to see the trip.",
                                                  color=ft.Colors.ON_SURFACE_VARIANT),
        ])],
    )


def main(page: ft.Page):
    page.title = "Errors across layers"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BLUE_GREY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
