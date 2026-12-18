"""
Module 17 Exercise - Live Class Poll
====================================
The teacher (the HOST: whoever joins the room first) asks a question
with a few options. Everyone else votes from their own phone or laptop,
and the bars move on every screen as the votes come in. The host can
close the poll to freeze the result, open it again, or ask a new one.

The server (server/live_server.py, the /poll rooms) is in charge: it
holds the question, the votes and who the host is, and sends everyone
the whole poll after each change. Each person's copy also says how THEY
voted ("your_vote").

Part A: the logic, without a screen. Check it with:
    python exercise/poll.py --test

Part B: the app. Start the server, then open two or three tabs:
    python server/live_server.py
    flet run --web exercise/poll.py
"""

import sys
from pathlib import Path

# The module's shared code lives in ../examples (live_link.py, room_ui.py)
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
if not EXAMPLES.exists():                     # the solution lives elsewhere: find the module's examples
    EXAMPLES = Path(__file__).resolve().parents[2] / "flet_start_claude" / "17-Real-Time-Communication" / "examples"
sys.path.insert(0, str(EXAMPLES))

import flet as ft  # noqa: E402

from live_link import SERVER  # noqa: E402
from room_ui import StatusChip, new_player_id, presence_dot, use_room  # noqa: E402

MAX_OPTIONS = 6


# ==========================================================================
# PART A: the logic
# ==========================================================================

def percentages(counts: list[int]) -> list[int]:
    """A1: Whole-number percentages that ADD UP TO 100 (if anyone voted).

    Rounding each one doesn't work: 3 equal options round to 33 + 33 + 33 = 99.
    Use the LARGEST REMAINDER method:
      1. give each option the whole part of its share (rounded DOWN)
      2. hand out the points still missing, one each, to the options that
         lost the most in step 1 (on a tie, the earlier option first)
    [1, 1, 1] -> [34, 33, 33]    [2, 1] -> [67, 33]    [0, 0] -> [0, 0]    [] -> []
    Tip: c * 100 // total is the whole part, c * 100 % total what was lost."""
    raise NotImplementedError  # TODO A1


def join_names(names: list[str]) -> str:
    """'Pizza', 'Pizza and Tacos', 'Pizza, Tacos and Soup' (given to you)."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def standing_text(options: list[str], counts: list[int], is_open: bool) -> str:
    """A2: One line about who's winning.
        nobody has voted:        "No votes yet"
        open, one leader:        "Pizza is ahead"
        open, a tie at the top:  "Pizza and Tacos are tied"   (use join_names)
        closed, one winner:      "Pizza won"
        closed, a tie:           "Tie: Pizza and Tacos"
    Tied names come in option order."""
    raise NotImplementedError  # TODO A2


def parse_options(text: str) -> list[str]:
    """A3: The host types one option per line. Strip the spaces around each one,
    skip empty lines, and skip repeats, ignoring case (keep the FIRST spelling).
    Then raise ValueError("Give at least 2 options") if fewer than 2 are left,
    or ValueError("6 options at most") if more than MAX_OPTIONS."""
    raise NotImplementedError  # TODO A3


def voted_text(people: list[dict]) -> str:
    """A4: `people` come from the server, like {"name": "Ana", "online": True, "voted": False}.
        nobody has voted (or nobody's there):  "Nobody has voted yet"
        everyone has:                          "Everyone has voted (4)"
        otherwise:                             "3 of 5 have voted"
    Everyone in the room counts, online or not."""
    raise NotImplementedError  # TODO A4


def pending_vote(pending: dict) -> int | None:
    """A5: room.pending maps req number -> a message we sent that has no answer yet
    (room_ui.use_room). Return the "option" of the NEWEST (highest req) message
    whose "type" is "vote", or None if there isn't one."""
    raise NotImplementedError  # TODO A5


def shown_counts(counts: list[int], your_vote: int | None, guess: int | None) -> list[int]:
    """A6: The counts to DRAW while your vote is on its way (optimistic, Example 05).
    The server's `counts` already include `your_vote` (None if you haven't voted).
      * guess is None, or the same as your_vote: the same numbers (as a new list)
      * otherwise: one less for your_vote (if you had one), one more for guess
    Never change the list you were given: it's the server's state."""
    raise NotImplementedError  # TODO A6


def vote_block_reason(state: dict | None, live: bool) -> str | None:
    """A7: Why can't you vote right now? Check in this order:
        not live:                       "Not connected"
        state is None:                  "Joining…"
        no options yet:                 "Waiting for the host to ask a question"
        state["open"] is False:         "Voting is closed"
    Return None when you CAN vote."""
    raise NotImplementedError  # TODO A7


# ==========================================================================
# PART B: the app
# ==========================================================================

def todo(text: str) -> ft.Control:
    return ft.Container(padding=12, border_radius=8, bgcolor=ft.Colors.ERROR_CONTAINER,
                        content=ft.Text(text, color=ft.Colors.ON_ERROR_CONTAINER))


def option_bar(label: str, count: int, percent: int, is_yours: bool, guessed: bool, on_vote,
               enabled: bool) -> ft.Control:
    """B1: One option as a bar you can tap to vote: the bar's coloured part is
    `percent` wide. On top: the label (and a check mark if it's yours), and
    "count · percent%" on the right. While `guessed` (your vote is on its way)
    show the numbers in italics. Only clickable when `enabled`."""
    return todo("TODO B1: option_bar()")


def poll_header(question: str, is_open: bool, standing: str, voted: str) -> ft.Control:
    """B2: The question (big), an OPEN or CLOSED label, and under it the
    standing text (A2) and the voted text (A4)."""
    return todo("TODO B2: poll_header()")


def people_row(people: list[dict], host: str | None, you: str) -> ft.Control:
    """B3: Everyone in the room, as small chips that wrap onto more lines:
    a presence dot, the name ("(you)" after yours, a star icon for the host),
    and a check mark for those who have voted."""
    return todo("TODO B3: people_row()")


def host_tools(is_open: bool, live: bool, on_toggle, on_new_question) -> ft.Control:
    """B4: The host's buttons: "Close voting" (or "Open voting" when closed),
    and "New question". Disabled when not live."""
    return todo("TODO B4: host_tools()")


# --------------------------------------------------------------------------
# Given to you: the rest of the app. Read it; it calls your functions.
# --------------------------------------------------------------------------


def safe(fn, *args, fallback=None):
    """Call a Part A function; until it's written, use `fallback` instead."""
    try:
        return fn(*args)
    except NotImplementedError:
        return fallback


@ft.component
def AskForm(live: bool, on_ask, on_cancel=None):
    """The host's form: a question and one option per line."""
    question, set_question = ft.use_state("")
    options_text, set_options_text = ft.use_state("")
    error, set_error = ft.use_state(None)

    async def ask(e):
        if not question.strip():
            set_error("Write a question")
            return
        try:
            options = safe(parse_options, options_text,
                           fallback=[line.strip() for line in options_text.splitlines() if line.strip()])
        except ValueError as ex:
            set_error(str(ex))
            return
        set_error(None)
        await on_ask(question.strip(), options)

    return ft.Card(content=ft.Container(padding=16, content=ft.Column(
        spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
        ft.Text("Ask the room", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.TextField(label="Question", value=question, on_change=lambda e: set_question(e.control.value),
                     max_length=120),
        ft.TextField(label="Options, one per line", value=options_text, multiline=True, min_lines=3, max_lines=6,
                     on_change=lambda e: set_options_text(e.control.value)),
        *([ft.Text(error, color=ft.Colors.ERROR)] if error else []),
        ft.Row(alignment=ft.MainAxisAlignment.END, controls=[
            *([ft.TextButton("Cancel", on_click=lambda e: on_cancel())] if on_cancel else []),
            ft.FilledButton("Ask", icon=ft.Icons.SEND, on_click=ask, disabled=not live),
        ]),
    ])))


@ft.component
def PollScreen(name: str, code: str, player: str, on_leave):
    page = ft.context.page
    room = use_room("poll", code, player, name)
    asking, set_asking = ft.use_state(False)

    def say(text):
        page.show_dialog(ft.SnackBar(ft.Text(text), behavior=ft.SnackBarBehavior.FLOATING))

    def show_error():
        if room.error:
            say(room.error["message"])

    def show_lost():
        if room.lost:
            say("The connection dropped. Check that your vote shows.")

    ft.use_effect(show_error, [room.error])
    ft.use_effect(show_lost, [room.lost])

    state, live = room.state, room.status.live
    is_host = bool(state) and state["host"] == player

    async def ask(question, options):
        if await room.request({"type": "ask", "question": question, "options": options}) is not None:
            set_asking(False)

    async def toggle(e):
        await room.request({"type": "close" if state["open"] else "open"})

    def vote(option):
        return lambda e: room.request({"type": "vote", "option": option})

    body = []
    if state is None:
        body.append(ft.Container(padding=40, alignment=ft.Alignment.CENTER, content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[ft.ProgressRing(), ft.Text(room.status.text()),
                      ft.Text(room.status.error, size=12, color=ft.Colors.ON_SURFACE_VARIANT)])))
    else:
        if is_host and (asking or not state["options"]):
            body.append(AskForm(live, ask, on_cancel=(lambda: set_asking(False)) if state["options"] else None))
        if state["options"]:
            guess = safe(pending_vote, room.pending)
            counts = safe(shown_counts, state["counts"], state["your_vote"], guess, fallback=state["counts"])
            percents = safe(percentages, counts, fallback=[0] * len(counts))
            yours = guess if guess is not None else state["your_vote"]
            reason = safe(vote_block_reason, state, live)
            body += [
                poll_header(state["question"], state["open"],
                            safe(standing_text, state["options"], counts, state["open"], fallback="(A2)"),
                            safe(voted_text, state["people"], fallback="(A4)")),
                *[option_bar(label, counts[i], percents[i], yours == i, guess is not None and guess == i,
                             vote(i), reason is None)
                  for i, label in enumerate(state["options"])],
                ft.Text(reason or "Tap an option to vote. You can change your mind while it's open.",
                        size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ]
            if is_host and not asking:
                body.append(host_tools(state["open"], live, toggle, lambda e: set_asking(True)))
        elif not is_host:
            host = next((p["name"] for p in state["people"] if p["id"] == state["host"]), "the host")
            body.append(ft.Text(f"Waiting for {host} to ask a question…", color=ft.Colors.ON_SURFACE_VARIANT))
        body += [ft.Divider(), ft.Text("In the room", theme_style=ft.TextThemeStyle.TITLE_SMALL),
                 people_row(state["people"], state["host"], player)]

    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.LOGOUT, tooltip="Leave", on_click=lambda e: on_leave()),
            title=ft.Text(f"Poll {code}"),
            bgcolor=ft.Colors.SURFACE_CONTAINER,
        ),
        controls=[
            ft.Row(controls=[
                ft.Text(f"{name}{' · host' if is_host else ''}", color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                StatusChip(room.status, on_retry=room.retry_now, show_error=False),
            ]),
            *body,
        ],
    )


@ft.component
def JoinScreen(on_join):
    name, set_name = ft.use_state("")
    code, set_code = ft.use_state("CLASS1")

    def join(e=None):
        if name.strip() and code.strip():
            on_join(name.strip()[:20], "".join(ch for ch in code.upper() if ch.isalnum())[:8])

    return ft.View(route="/", appbar=ft.AppBar(title=ft.Text("Live poll"), bgcolor=ft.Colors.SURFACE_CONTAINER),
                   controls=[ft.Column(spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                       ft.Icon(ft.Icons.POLL_OUTLINED, size=56, color=ft.Colors.PRIMARY),
                       ft.Text("The first person in a room is its host.", text_align=ft.TextAlign.CENTER,
                               color=ft.Colors.ON_SURFACE_VARIANT),
                       ft.TextField(label="Your name", value=name, autofocus=True,
                                    on_change=lambda e: set_name(e.control.value)),
                       ft.TextField(label="Room code", value=code, on_change=lambda e: set_code(e.control.value),
                                    on_submit=join),
                       ft.FilledButton("Join", icon=ft.Icons.LOGIN, on_click=join, height=48,
                                       disabled=not (name.strip() and code.strip())),
                       ft.Text(f"Server: {SERVER}", size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                               text_align=ft.TextAlign.CENTER),
                   ])])


@ft.component
def App():
    player = ft.use_ref(new_player_id).current
    joined, set_joined = ft.use_state(None)            # None, or (name, code)
    if joined is None:
        return JoinScreen(lambda name, code: set_joined((name, code)))
    name, code = joined
    return PollScreen(name, code, player, lambda: set_joined(None), key=f"{code}/{name}")


def main(page: ft.Page):
    page.title = "Live poll"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.LIGHT_GREEN)
    page.render_views(App)


# ==========================================================================
# Self-test: python exercise/poll.py --test
# ==========================================================================

def run_tests() -> None:
    results = []

    def check(name, fn):
        try:
            ok = bool(fn())
            results.append((name, ok, ""))
        except NotImplementedError:
            results.append((name, False, "not done yet"))
        except Exception as ex:
            results.append((name, False, f"{type(ex).__name__}: {ex}"))

    def raises(fn, text):
        try:
            fn()
        except ValueError as ex:
            return text in str(ex)
        return False

    check("A1 percentages: [1,1,1] -> [34,33,33], [2,1] -> [67,33], [5] -> [100]",
          lambda: (percentages([1, 1, 1]), percentages([2, 1]), percentages([5])) == ([34, 33, 33], [67, 33], [100]))
    check("A1 percentages: nobody voted, no options, and 7 equal options still add up to 100",
          lambda: percentages([0, 0]) == [0, 0] and percentages([]) == []
          and percentages([1] * 7) == [15, 15, 14, 14, 14, 14, 14])
    opts = ["Pizza", "Tacos", "Soup"]
    check("A2 standing_text while open: no votes, ahead, tied, three-way tie",
          lambda: [standing_text(opts, c, True) for c in ([0, 0, 0], [1, 3, 0], [2, 2, 1], [1, 1, 1])]
          == ["No votes yet", "Tacos is ahead", "Pizza and Tacos are tied", "Pizza, Tacos and Soup are tied"])
    check("A2 standing_text when closed: won, tie",
          lambda: [standing_text(opts, c, False) for c in ([4, 1, 0], [0, 2, 2])]
          == ["Pizza won", "Tie: Tacos and Soup"])
    check("A3 parse_options: strips, skips blanks and repeats (ignoring case)",
          lambda: parse_options(" Pizza \n\ntacos\nPIZZA\n  Soup  \n") == ["Pizza", "tacos", "Soup"])
    check("A3 parse_options: too few (after removing repeats), too many",
          lambda: raises(lambda: parse_options("Pizza\npizza\n"), "at least 2")
          and raises(lambda: parse_options("\n".join("abcdefg")), "6 options at most"))
    p = lambda voted, online=True: {"name": "x", "online": online, "voted": voted}
    check("A4 voted_text: nobody, some (offline people count), everyone, empty room",
          lambda: (voted_text([p(False), p(False)]), voted_text([p(True), p(False, False), p(True)]),
                   voted_text([p(True)] * 4), voted_text([]))
          == ("Nobody has voted yet", "2 of 3 have voted", "Everyone has voted (4)", "Nobody has voted yet"))
    check("A5 pending_vote: the newest vote wins; other messages don't count",
          lambda: pending_vote({3: {"type": "vote", "option": 1}, 7: {"type": "vote", "option": 0},
                                9: {"type": "close"}}) == 0
          and pending_vote({4: {"type": "ask"}}) is None and pending_vote({}) is None)

    def a6():
        counts = [2, 1]
        ok = (shown_counts(counts, 0, 1) == [1, 2] and shown_counts(counts, None, 0) == [3, 1]
              and shown_counts(counts, 1, 1) == [2, 1] and shown_counts(counts, 1, None) == [2, 1])
        return ok and counts == [2, 1] and shown_counts(counts, 0, None) is not counts

    check("A6 shown_counts: moves your vote, adds a first vote, never changes the server's list", a6)
    state = {"options": ["a", "b"], "open": True}
    check("A7 vote_block_reason: in order: not live, joining, no question, closed, then None",
          lambda: (vote_block_reason(None, False), vote_block_reason(None, True),
                   vote_block_reason({"options": [], "open": False}, True),
                   vote_block_reason({**state, "open": False}, True), vote_block_reason(state, True))
          == ("Not connected", "Joining…", "Waiting for the host to ask a question", "Voting is closed", None))

    for name, ok, why in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"   ({why})" if why and not ok else ""))
    passed = sum(ok for _, ok, _ in results)
    print(f"\n{passed}/{len(results)} passed")
    if passed == len(results):
        print("Part A done. Now start the server and: flet run --web exercise/poll.py")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    else:
        ft.run(main)
