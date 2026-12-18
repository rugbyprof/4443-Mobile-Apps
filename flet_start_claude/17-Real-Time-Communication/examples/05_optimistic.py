"""
Example 05 - Waiting for the server, or guessing (optimistic updates)
=====================================================================
(Start the server first: python server/live_server.py)

With the server in charge, a click goes on a round trip:

    click ──► request ──► server applies it ──► new state ──► screen

On a good network that's 20 ms and nobody notices. Set "Network lag"
to 1 s and press +1: in "Wait for the server" mode nothing happens for a
second. The app feels broken, even though it's right.

OPTIMISTIC mode shows the change AT ONCE, as a guess:

    shown score = the server's score + my requests it hasn't answered yet

The guess is drawn differently (italic, a small sync icon) until the
server's answer arrives. Then the server's number takes over, and the
guess is dropped. If the server REFUSES (try "+20": the server only
allows -10 to 10), the guess just disappears, and a message says why.
That's a ROLLBACK, and it's free: the screen never changed the real
state, it only drew the pending requests on top of it.

How do we know which answer belongs to which click? room.request() gives
each message a number (`req`), and the server puts it in the `cause` of
the state it broadcasts, with `by` = who asked. (Everyone gets that
broadcast: match BOTH, or Ben's req 3 would clear your req 3.)

CONFLICTS. Two tabs press "+1 for Ana" in the same millisecond: the
server applies one, then the other, and everyone ends at +2. Nothing is
lost, because we send what the user MEANT ("add 1"), not what they saw
plus one ("set to 6"). Two "set to 6"s would make 6, not 7.

Run it (two tabs help):
    flet run --web examples/05_optimistic.py
"""

import random

import flet as ft
from room_ui import StatusChip, new_player_id, presence_dot, use_room

ROOM = "OPTIMIST"
LAGS = {"none": 0.0, "1 s": 1.0, "3 s": 3.0}


def pending_points(pending: dict, player_id: str) -> int:
    """The points my unanswered requests would add to this player."""
    return sum(m["points"] for m in pending.values() if m.get("type") == "add" and m.get("player") == player_id)


@ft.component
def App():
    page = ft.context.page
    me = ft.use_ref(new_player_id).current
    name = ft.use_ref(lambda: random.choice(["Ana", "Ben", "Chen", "Dara", "Eli"])).current
    lag_label, set_lag_label = ft.use_state("1 s")
    optimistic, set_optimistic = ft.use_state(False)

    room = use_room("score", ROOM, me, name, lag=LAGS[lag_label])

    # Tell the user when the server said no, or a reconnect swallowed requests.
    def show_error():
        if room.error:
            page.show_dialog(ft.SnackBar(ft.Text(f"Refused: {room.error['message']}. Undone."),
                                         behavior=ft.SnackBarBehavior.FLOATING))

    ft.use_effect(show_error, [room.error])

    def show_lost():
        if room.lost:
            n = room.lost["count"]
            page.show_dialog(ft.SnackBar(ft.Text(f"The connection dropped: {n} change{'s' * (n != 1)} may not "
                                                 "have arrived. Check the scores."),
                                         behavior=ft.SnackBarBehavior.FLOATING))

    ft.use_effect(show_lost, [room.lost])

    def player_row(p):
        waiting = pending_points(room.pending, p["id"])
        if optimistic and waiting:
            score = ft.Row(tight=True, spacing=4, controls=[
                ft.Icon(ft.Icons.SYNC, size=14, color=ft.Colors.PRIMARY),
                ft.Text(str(p["score"] + waiting), size=22, italic=True, color=ft.Colors.PRIMARY, width=48,
                        text_align=ft.TextAlign.RIGHT),
            ])
        else:
            score = ft.Row(tight=True, spacing=4, controls=[
                ft.ProgressRing(width=14, height=14, stroke_width=2, visible=bool(waiting)),
                ft.Text(str(p["score"]), size=22, weight=ft.FontWeight.BOLD, width=48,
                        text_align=ft.TextAlign.RIGHT),
            ])

        def add(points):
            return lambda e: room.request({"type": "add", "player": p["id"], "points": points})

        return ft.Container(
            padding=ft.Padding.symmetric(vertical=6),
            content=ft.Column(
                spacing=2,
                controls=[
                    ft.Row(controls=[
                        presence_dot(p["online"]),
                        ft.Text(p["name"] + (" (you)" if p["id"] == me else ""), expand=True,
                                theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                        score,
                    ]),
                    ft.Row(spacing=4, controls=[
                        ft.OutlinedButton("−1", on_click=add(-1), disabled=not room.status.live),
                        ft.OutlinedButton("+1", on_click=add(1), disabled=not room.status.live),
                        ft.OutlinedButton("+20", on_click=add(20), disabled=not room.status.live,
                                          tooltip="The server only allows -10 to 10"),
                        ft.Text(f"{waiting:+d} waiting" if waiting and not optimistic else "",
                                size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ]),
                ],
            ),
        )

    players = room.state["players"] if room.state else []
    return ft.View(
        route="/",
        scroll=ft.ScrollMode.AUTO,
        appbar=ft.AppBar(title=ft.Text("Optimistic updates"), bgcolor=ft.Colors.SURFACE_CONTAINER),
        controls=[
            ft.Row(controls=[
                ft.Text(f"{name} · room {ROOM}", color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                StatusChip(room.status, on_retry=room.retry_now, show_error=False),
            ]),
            ft.Text("Network lag (added before each send)", size=12),
            ft.SegmentedButton(
                selected=[lag_label],
                on_change=lambda e: set_lag_label(e.control.selected[0]),
                segments=[ft.Segment(value=k, label=ft.Text(k)) for k in LAGS],
            ),
            ft.Text("Show a change", size=12),
            ft.SegmentedButton(
                selected=["guess" if optimistic else "wait"],
                on_change=lambda e: set_optimistic(e.control.selected[0] == "guess"),
                segments=[ft.Segment(value="wait", label=ft.Text("Wait for the server")),
                          ft.Segment(value="guess", label=ft.Text("Optimistic"))],
            ),
            ft.Divider(),
            *[player_row(p) for p in players],
            ft.Divider(),
            ft.Text(f"Sent, no answer yet: {len(room.pending)}   ·   room version: "
                    f"{room.state['version'] if room.state else '–'}",
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            *[ft.Text(entry["text"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)
              for entry in (room.state["log"][:5] if room.state else [])],
        ],
    )


def main(page: ft.Page):
    page.title = "Optimistic updates"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.TEAL)
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
