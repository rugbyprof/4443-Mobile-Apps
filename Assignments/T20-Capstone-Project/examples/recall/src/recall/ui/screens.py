"""
screens.py - Recall's six screens, the route table, and App()
=============================================================
    /                       DecksScreen     today's work, every deck, + a new deck
    /decks/:id              DeckScreen      one deck: study, search, add and edit cards
    /decks/:id/study        StudyScreen     question, answer, Again / Hard / Good / Easy
    /library                LibraryScreen   decks to download from the deck library
    /stats                  StatsScreen     streak, retention, the last and next 7 days
    /settings               SettingsScreen  new cards a day, theme, the library's address

The routes are NESTED (Module 09), so a phone's back button always goes
one level up: study -> deck -> decks. Each screen reads RecallState from
StateContext, draws it, and passes what the user does to its commands.
What's typed into an open dialog is the screen's own (use_state); what
other screens need lives in the view model (Module 15).
"""

from __future__ import annotations

import flet as ft

from ..state import RecallState
from .components import (bar_chart, card_tile, deck_tile, empty_state, flash_card, muted, page_body, progress,
                         rating_buttons, snack, stat_tile)
from .context import ActionsContext, StateContext
from .dialogs import card_dialog, confirm_dialog, deck_dialog

PHONES = (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)


def go(route: str):
    ft.context.page.navigate(route)


def route_id() -> int | None:
    try:
        return int(ft.use_route_params().get("id", ""))
    except ValueError:
        return None


def change(set_fields, set_errors):
    """A field handler for a form kept in use_state: store the text, clear that field's error."""
    def on_field(name, value):
        set_fields(lambda f: {**f, name: value} if f is not None else f)
        set_errors(lambda e: {k: v for k, v in e.items() if k not in (name, "form")})
    return on_field


# ---------------------------------------------------------------------------------------------
@ft.component
def DecksScreen():
    state: RecallState = ft.use_context(StateContext)
    extra_actions = ft.use_context(ActionsContext)
    draft, set_draft = ft.use_state(None)              # None, or {"name":, "description":} while adding
    errors, set_errors = ft.use_state({})

    def open_new():
        set_errors({})
        set_draft({"name": "", "description": ""})

    def save():
        outcome = state.create_deck(draft)
        if outcome.ok:
            set_draft(None)
            snack(outcome.message)
            go(f"/decks/{outcome.value.id}")
        else:
            set_errors(outcome.errors)

    ft.use_dialog(deck_dialog("New deck", draft, errors, change(set_draft, set_errors), save,
                              lambda: set_draft(None)) if draft is not None else None)

    to_study = sum(s.to_study for s in state.decks)
    streak = state.stats.streak
    today = ft.Container(padding=16, border_radius=16, bgcolor=ft.Colors.PRIMARY_CONTAINER, content=ft.Row([
        ft.Column(spacing=0, expand=True, controls=[
            ft.Text("Today", color=ft.Colors.ON_PRIMARY_CONTAINER),
            ft.Text(f"{to_study} card{'' if to_study == 1 else 's'} to study" if to_study else "All done for today",
                    key="today", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_PRIMARY_CONTAINER),
        ]),
        ft.Column(spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT, color=ft.Colors.ON_PRIMARY_CONTAINER if streak else ft.Colors.OUTLINE),
            ft.Text(f"{streak} day{'' if streak == 1 else 's'}", size=12, color=ft.Colors.ON_PRIMARY_CONTAINER),
        ]),
    ]))

    if state.decks:
        decks = ft.ResponsiveRow(spacing=8, run_spacing=0, controls=[
            ft.Container(col={"xs": 12, "md": 6}, content=deck_tile(s, on_open=lambda deck_id: go(f"/decks/{deck_id}")))
            for s in state.decks])
    else:
        decks = empty_state(ft.Icons.STYLE_OUTLINED, "No decks yet",
                            "Make your own, or get a ready-made one from the library.",
                            ft.FilledButton("New deck", icon=ft.Icons.ADD, on_click=lambda e: open_new()),
                            ft.OutlinedButton("Library", icon=ft.Icons.CLOUD_DOWNLOAD_OUTLINED,
                                              on_click=lambda e: go("/library")))

    return ft.View(
        route=ft.use_view_path(), padding=0,
        appbar=ft.AppBar(title=ft.Text("Recall"), center_title=False, actions=[
            ft.IconButton(ft.Icons.CLOUD_DOWNLOAD_OUTLINED, tooltip="Library", on_click=lambda e: go("/library")),
            ft.IconButton(ft.Icons.INSIGHTS, tooltip="Statistics", on_click=lambda e: go("/stats")),
            ft.IconButton(ft.Icons.SETTINGS_OUTLINED, tooltip="Settings", on_click=lambda e: go("/settings")),
            *extra_actions(),
        ]),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New deck",
                                                       on_click=lambda e: open_new()),
        controls=[ft.SafeArea(expand=True, content=page_body(today, decks, ft.Container(height=72)))],
    )


# ---------------------------------------------------------------------------------------------
@ft.component
def DeckScreen():
    state: RecallState = ft.use_context(StateContext)
    deck_id = route_id()
    query, set_query = ft.use_state("")
    card_form, set_card_form = ft.use_state(None)        # None, or {"id": None or card id, "front":, "back":}
    added, set_added = ft.use_state(0)                  # cards added since the Add dialog opened
    deck_form, set_deck_form = ft.use_state(None)        # None, or {"name":, "description":}
    deleting, set_deleting = ft.use_state(False)
    errors, set_errors = ft.use_state({})

    deck = state.deck(deck_id) if deck_id is not None else None
    summary = state.summary(deck_id)

    def open_card(card=None):
        set_errors({})
        set_added(0)
        set_card_form({"id": card.id, "front": card.front, "back": card.back} if card else
                      {"id": None, "front": "", "back": ""})

    def save_card():
        if card_form["id"] is None:
            outcome = state.add_card(deck_id, card_form)
            if outcome.ok:                                   # stay open for the next card
                set_card_form({"id": None, "front": "", "back": ""})
                set_added(added + 1)
                return set_errors({})
        else:
            outcome = state.edit_card(card_form["id"], card_form)
            if outcome.ok:
                set_card_form(None)
                return snack(outcome.message)
        set_errors(outcome.errors)

    def delete_card():
        outcome = state.delete_card(card_form["id"])
        set_card_form(None)
        snack(outcome.message or outcome.errors.get("form", ""))

    def save_deck():
        outcome = state.edit_deck(deck_id, deck_form)
        if outcome.ok:
            set_deck_form(None)
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    def delete_deck():
        outcome = state.delete_deck(deck_id)
        if outcome.ok:
            set_deleting(False)
            go("/")
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    def study():
        outcome = state.start_study(deck_id)
        if outcome.ok:
            go(f"/decks/{deck_id}/study")
        else:
            snack(outcome.errors.get("form", ""))

    on_card_field = change(set_card_form, set_errors)
    ft.use_dialog(card_dialog(
        "New card" if card_form["id"] is None else "Edit card", card_form, errors, added,
        on_card_field, save_card, lambda: set_card_form(None),
        on_delete=None if card_form["id"] is None else delete_card,
    ) if card_form is not None and deck else None)
    ft.use_dialog(deck_dialog("Edit deck", deck_form, errors, change(set_deck_form, set_errors), save_deck,
                              lambda: set_deck_form(None)) if deck_form is not None and deck else None)
    ft.use_dialog(confirm_dialog(
        f"Delete {deck.name}?", f"Its {summary.total if summary else 0} cards and their history will be deleted.",
        "Delete", errors.get("form", ""), delete_deck, lambda: set_deleting(False)) if deleting and deck else None)

    if deck is None:
        return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text("Deck")), controls=[
            muted("This deck isn't there any more."), ft.TextButton("All decks", on_click=lambda e: go("/"))])

    cards = state.cards(deck_id, query)
    to_study = summary.to_study if summary else 0
    today = state.stats.next_7_days[0][0] if state.stats.next_7_days else None
    header = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        *([muted(deck.description)] if deck.description else []),
        ft.FilledButton(
            f"Study {to_study} card{'' if to_study == 1 else 's'}" if to_study else "Nothing to study now",
            icon=ft.Icons.PLAY_ARROW, disabled=not to_study, on_click=lambda e: study(),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=16))),
        ft.TextField(key="search", hint_text="Search questions and answers", prefix_icon=ft.Icons.SEARCH, dense=True,
                     value=query, border=ft.OutlineInputBorder(border_radius=24),
                     on_change=lambda e: set_query(e.control.value)),
    ])
    if cards:
        listing = ft.Column(spacing=0, controls=[card_tile(c, today, open_card) for c in cards])
    elif query:
        listing = muted("No card matches.", text_align=ft.TextAlign.CENTER)
    else:
        listing = empty_state(ft.Icons.NOTE_ADD_OUTLINED, "No cards yet", "Press + to write the first one.")

    return ft.View(
        route=ft.use_view_path(), padding=0,
        appbar=ft.AppBar(title=ft.Text(deck.name), center_title=False, actions=[
            ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Rename deck",
                          on_click=lambda e: (set_errors({}), set_deck_form({"name": deck.name,
                                                                              "description": deck.description}))),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete deck",
                          on_click=lambda e: (set_errors({}), set_deleting(True))),
        ]),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New card",
                                                       on_click=lambda e: open_card()),
        controls=[ft.SafeArea(expand=True, content=page_body(
            header, muted(f"{summary.total if summary else 0} cards", size=12), listing, ft.Container(height=72)))],
    )


# ---------------------------------------------------------------------------------------------
@ft.component
def StudyScreen():
    state: RecallState = ft.use_context(StateContext)
    page = ft.context.page
    deck_id = route_id()
    haptics = ft.use_ref(lambda: ft.HapticFeedback() if page.platform in PHONES else None).current
    s = state.session

    def start_if_needed():
        if deck_id is not None and (s is None or s.deck_id != deck_id):
            state.start_study(deck_id)                     # opened by a link, not the Study button

    ft.use_effect(start_if_needed, [deck_id])

    async def rate(rating):
        outcome = state.answer(rating)
        if not outcome.ok:
            return snack(outcome.errors.get("form", ""))
        if haptics:                                        # Module 16: a little buzz on a phone
            try:
                await (haptics.heavy_impact() if rating == 1 else haptics.light_impact())
            except Exception:
                pass

    def finish():
        state.end_study()
        go(f"/decks/{deck_id}")

    if s is None or s.deck_id != deck_id:
        body = [ft.ProgressRing()]
        title = "Study"
    elif s.done:
        title = s.deck_name
        body = [empty_state(
            ft.Icons.CELEBRATION_OUTLINED, "Session complete" if s.answered else "Nothing to study",
            f"{s.answered} answers, {s.forgotten} forgotten. Come back tomorrow for the next ones."
            if s.answered else "There are no cards due in this deck right now.",
            ft.FilledButton("Back to the deck", on_click=lambda e: finish()))]
    else:
        title = s.deck_name
        card = s.card
        bottom = (rating_buttons(state.choices(), rate) if s.revealed else
                  ft.FilledButton("Show answer", key="show", on_click=lambda e: state.reveal(),
                                  style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=18))))
        body = [
            progress(s.answered, s.answered + s.remaining),
            muted(f"{s.remaining} to go" + (f" · {s.forgotten} again" if s.forgotten else ""), size=12),
            flash_card(card.front, "New card" if card.is_new else "Question", card.back if s.revealed else None),
            bottom,
        ]

    return ft.View(route=ft.use_view_path(), padding=0, appbar=ft.AppBar(title=ft.Text(title), center_title=False),
                   controls=[ft.SafeArea(expand=True, content=page_body(*body, spacing=16))])


# ---------------------------------------------------------------------------------------------
@ft.component
def LibraryScreen():
    state: RecallState = ft.use_context(StateContext)

    async def load():
        if state.library_status != "ready":
            await state.load_library()

    ft.use_effect(load, [])

    async def add(library_id):
        outcome = await state.add_from_library(library_id)
        snack(outcome.message or outcome.errors.get("form", ""))

    status = state.library_status
    if status in ("idle", "loading"):
        body = [ft.Row([ft.ProgressRing(width=24, height=24), muted("Asking the library...")],
                       alignment=ft.MainAxisAlignment.CENTER)]
    elif status == "error":
        body = [empty_state(ft.Icons.CLOUD_OFF, "The library isn't available", state.library_error,
                            ft.FilledButton("Try again", icon=ft.Icons.REFRESH, on_click=lambda e: state.load_library()),
                            ft.OutlinedButton("Settings", on_click=lambda e: go("/settings")))]
    elif not state.library:
        body = [empty_state(ft.Icons.INBOX_OUTLINED, "The library is empty", "No shared decks yet.")]
    else:
        added, busy = state.library_added, state.library_busy

        def action(d):
            if d.id in added:
                return ft.Row(tight=True, controls=[ft.Icon(ft.Icons.CHECK, color=ft.Colors.PRIMARY, size=18),
                                                    muted("Added")])
            if busy == d.id:
                return ft.ProgressRing(width=22, height=22)
            return ft.OutlinedButton("Add", disabled=bool(busy), on_click=lambda e, i=d.id: add(i))

        body = [muted(f"Shared decks from {state.library_url}", size=12)] + [
            ft.Card(key=f"library-{d.id}", content=ft.ListTile(
                title=ft.Text(d.name, weight=ft.FontWeight.W_500),
                subtitle=ft.Text(f"{d.description} · {d.cards} cards" if d.description else f"{d.cards} cards"),
                trailing=action(d)))
            for d in state.library]

    return ft.View(route=ft.use_view_path(), padding=0,
                   appbar=ft.AppBar(title=ft.Text("Library"), center_title=False, actions=[
                       ft.IconButton(ft.Icons.REFRESH, tooltip="Refresh", on_click=lambda e: state.load_library())]),
                   controls=[ft.SafeArea(expand=True, content=page_body(*body))])


# ---------------------------------------------------------------------------------------------
@ft.component
def StatsScreen():
    state: RecallState = ft.use_context(StateContext)
    st = state.stats
    today = st.last_7_days[-1][0] if st.last_7_days else None
    retention = "—" if st.retention is None else f"{round(st.retention * 100)}%"
    body = [
        ft.ResponsiveRow(spacing=8, run_spacing=8, controls=[
            stat_tile(f"{st.streak}", "day streak", ft.Icons.LOCAL_FIRE_DEPARTMENT, key="streak"),
            stat_tile(f"{st.reviews_today}", "answers today", ft.Icons.TODAY, key="answers-today"),
            stat_tile(retention, "remembered (30 days)", ft.Icons.PSYCHOLOGY_OUTLINED, key="retention"),
            stat_tile(f"{st.mature_cards}/{st.total_cards}", "cards learned", ft.Icons.SCHOOL_OUTLINED, key="learned"),
        ]),
        bar_chart("Answers, last 7 days", st.last_7_days, highlight=today),
        bar_chart("Cards due, next 7 days", st.next_7_days, highlight=today),
        muted("A card is learned once it isn't due again for 3 weeks. 'Remembered' counts answers that "
              "weren't Again, for cards you had studied before.", size=12),
    ]
    return ft.View(route=ft.use_view_path(), padding=0,
                   appbar=ft.AppBar(title=ft.Text("Statistics"), center_title=False),
                   controls=[ft.SafeArea(expand=True, content=page_body(*body, spacing=20))])


# ---------------------------------------------------------------------------------------------
@ft.component
def SettingsScreen():
    state: RecallState = ft.use_context(StateContext)
    current = state.settings
    fields, set_fields = ft.use_state(lambda: {"new_per_day": str(current.new_per_day),
                                               "library_url": current.library_url})
    errors, set_errors = ft.use_state({})
    on_field = change(set_fields, set_errors)

    def save():
        outcome = state.save_settings(fields)
        if outcome.ok:
            snack(outcome.message)
        else:
            set_errors(outcome.errors)

    def theme(e):
        state.set_theme(e.control.selected[0])

    body = [
        ft.Text("Appearance", theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY),
        ft.SegmentedButton(selected=[current.theme], on_change=theme, segments=[
            ft.Segment(value="system", label=ft.Text("System"), icon=ft.Icon(ft.Icons.BRIGHTNESS_AUTO)),
            ft.Segment(value="light", label=ft.Text("Light"), icon=ft.Icon(ft.Icons.LIGHT_MODE)),
            ft.Segment(value="dark", label=ft.Text("Dark"), icon=ft.Icon(ft.Icons.DARK_MODE)),
        ]),
        ft.Text("Studying", theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY),
        ft.TextField(label="New cards per deck, per day", value=fields["new_per_day"], keyboard_type=ft.KeyboardType.NUMBER,
                     error=errors.get("new_per_day") or None, helper="0 to 100. Cards you've studied before always come back.",
                     on_change=lambda e: on_field("new_per_day", e.control.value), on_submit=lambda e: save()),
        ft.Text("Deck library", theme_style=ft.TextThemeStyle.TITLE_SMALL, color=ft.Colors.PRIMARY),
        ft.TextField(label="Library address", value=fields["library_url"], keyboard_type=ft.KeyboardType.URL,
                     hint_text="https://decks.example.edu", error=errors.get("library_url") or None, error_max_lines=2,
                     helper="Android emulator, course server: http://10.0.2.2:8000",
                     on_change=lambda e: on_field("library_url", e.control.value), on_submit=lambda e: save()),
        ft.Text(errors.get("form", ""), color=ft.Colors.ERROR, visible=bool(errors.get("form"))),
        ft.FilledButton("Save", icon=ft.Icons.SAVE_OUTLINED, on_click=lambda e: save()),
    ]
    return ft.View(route=ft.use_view_path(), padding=0,
                   appbar=ft.AppBar(title=ft.Text("Settings"), center_title=False),
                   controls=[ft.SafeArea(expand=True, content=page_body(*body))])


@ft.component
def NotFound():
    return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(title=ft.Text("Not found")), controls=[
        muted("There's nothing here."), ft.TextButton("All decks", on_click=lambda e: go("/"))])


ROUTES = [
    ft.Route(path="/", component=DecksScreen, children=[
        ft.Route(path="decks/:id", component=DeckScreen, children=[
            ft.Route(path="study", component=StudyScreen),
        ]),
        ft.Route(path="library", component=LibraryScreen),
        ft.Route(path="stats", component=StatsScreen),
        ft.Route(path="settings", component=SettingsScreen),
    ]),
]

THEME_MODES = {"light": ft.ThemeMode.LIGHT, "dark": ft.ThemeMode.DARK, "system": ft.ThemeMode.SYSTEM}


@ft.component
def App(state: RecallState, actions=lambda: []):
    """The whole app: the state for every screen, the routes, and the theme the user chose."""
    page = ft.context.page
    mode = THEME_MODES.get(state.settings.theme, ft.ThemeMode.SYSTEM)
    if page.theme_mode != mode:
        page.theme_mode = mode                       # Module 07: set during render, applied at once
    return StateContext(state, lambda: ActionsContext(
        actions, lambda: ft.Router(ROUTES, not_found=NotFound, manage_views=True)))

