"""
apptest.py - run a Flet app inside a test, with no window
=========================================================
A course helper. It starts your app the way `flet run` would, but
instead of a window it plugs in a pretend client that remembers
everything it's sent. Then a test can look at what's on the screen and
act like a user:

    async def test_issue_too_many():
        async with AppTester.start(main) as app:
            await app.tap(text="Arduino Uno")             # open the item
            await app.tap(text="Issue")                   # open the dialog
            await app.enter_text("50", label="How many are going out?")
            await app.tap(text="Issue", within=app.dialog)
            assert app.error_under("How many are going out?") == "Only 8 in stock"

Your app's own code runs for real: components, use_state, effects,
the Router, dialogs and SnackBars. Only the screen is missing, so this
can't tell you whether something LOOKS right (colours, sizes, overlap):
look at the app for that, or use `flet test` (Module 18, README 1.9).

What the pretend client does, like the real one:
    answers page.navigate()/push_route() by changing the route
    sends "dismiss" when a dialog is closed
    answers other client calls (SharedPreferences, Clipboard...) with None,
    or with what you put in AppTester.start(..., client={"get": "Ana"})

If a handler or effect raises, Flet catches it (the window would show a
red error screen). AppTester turns that back into a test failure that
prints the app's traceback, so a crash can never pass quietly.

It uses parts of Flet that aren't documented (Session, Connection), so
a future Flet version may need a change here. Written for Flet 1.1.
"""

from __future__ import annotations

import asyncio
import dataclasses
import re
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from typing import Any, Callable

import flet as ft
import msgpack
from flet.controls.context import _context_page, context
from flet.messaging.connection import Connection
from flet.messaging.protocol import (
    Message,
    MessageAction,
    RegisterClientResponseBody,
    configure_encode_object_for_msgpack,
)
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub

_encode = configure_encode_object_for_msgpack(ft.BaseControl)


class _PretendClient(Connection):
    """Stands in for the window. Encodes every message like the real
    connection does (Flet's diffing depends on that), and answers the
    calls the server makes to the client."""

    def __init__(self, answers: dict):
        super().__init__()
        self.messages = 0
        self.calls: list[tuple[str, dict]] = []      # every client call: (name, args)
        self.crashes: list[str] = []                 # tracebacks Flet sent instead of raising
        self.answers = answers
        self.session: Session | None = None

    def send_message(self, message: Message):
        msgpack.packb([message.action, message.body], default=_encode)
        self.messages += 1
        if message.action == MessageAction.SESSION_CRASHED:
            # A handler or effect raised. Flet catches it, logs it and tells the
            # window (which shows a red error screen); it never reaches the test.
            self.crashes.append(message.body.message)
        elif message.action == MessageAction.INVOKE_METHOD:
            body = message.body
            self.calls.append((body.name, body.args or {}))
            self.loop.call_soon(self._answer, body)

    def _answer(self, body):
        if self.session is None:
            return
        if body.name == "push_route":
            route = (body.args or {}).get("route", "/")
            self.session.handle_invoke_method_results(body.control_id, body.call_id, None, None)
            page = self.session.page
            self.session.apply_page_patch({"route": route})
            asyncio.ensure_future(self.session.dispatch_event(page._i, "route_change", {"route": route}))
            return
        answer = self.answers.get(body.name)
        result = answer(**(body.args or {})) if callable(answer) else answer
        self.session.handle_invoke_method_results(body.control_id, body.call_id, result, None)


def _children(control) -> list:
    """The controls directly inside `control` (a component's body counts)."""
    found = []
    for f in dataclasses.fields(control):
        if f.name in ("parent", "page") or (f.name.startswith("_") and f.name != "_b"):
            continue
        value = getattr(control, f.name, None)
        if isinstance(value, ft.BaseControl):
            found.append(value)
        elif isinstance(value, (list, tuple)):
            found.extend(v for v in value if isinstance(v, ft.BaseControl))
    return found


def _flatten(value) -> list:
    """A control, a component or a list of them -> the real controls (component bodies opened up)."""
    if isinstance(value, (list, tuple)):
        return [c for v in value for c in _flatten(v)]
    if isinstance(value, ft.BaseControl) and hasattr(value, "fn") and hasattr(value, "_b"):
        return _flatten(value._b)
    return [value] if isinstance(value, ft.BaseControl) else []


def _walk(control, seen=None):
    """Every visible control under `control`, depth first, in screen order."""
    seen = set() if seen is None else seen
    if control is None or id(control) in seen or getattr(control, "visible", True) is False:
        return
    seen.add(id(control))
    yield control
    for child in _children(control):
        yield from _walk(child, seen)


def text_of(control) -> str | None:
    """The words a control shows itself: a Text's value, or a button's label."""
    if isinstance(control, ft.Text):
        return control.value if control.value is not None else "".join(
            s.text or "" for s in (control.spans or []))
    content = getattr(control, "content", None)
    if isinstance(content, str):
        return content
    for name in ("text", "label"):
        value = getattr(control, name, None)
        if isinstance(value, str) and not isinstance(control, ft.TextField):
            return value
    return None


def texts_in(control) -> list[str]:
    """Every piece of text inside a control you built yourself: no app needed.

        card = summary_card(Summary(3, 11, 2000, 2), low_only=False, on_low=print)
        assert "$20.00" in texts_in(card)
    """
    return [t for c in _walk(control) if (t := text_of(c))]


def find_in(control, **how):
    """Like AppTester.find, inside a control you built yourself."""
    found = [c for c in _walk(control)
             if all(getattr(c, k, None) == v if k != "text" else text_of(c) == v for k, v in how.items())]
    if len(found) != 1:
        raise AssertionError(f"expected 1 control with {how}, found {len(found)}. Texts: {texts_in(control)}")
    return found[0]


class AppTester:
    def __init__(self, client: _PretendClient, session: Session, token):
        self._client = client
        self.session = session
        self.page: ft.Page = session.page
        self._token = token
        self._dismissed: set[int] = set()

    # --- starting and stopping ----------------------------------------------
    @classmethod
    @asynccontextmanager
    async def start(cls, main: Callable | None = None, *, component=None, args=(), views=None,
                    width=393, height=852, route="/", client: dict | None = None):
        """Run `main(page)`, or render `component(*args)` (views=True: with render_views).

            async with AppTester.start(main) as app: ...
            async with AppTester.start(component=App, args=(state,), views=True) as app: ...
        """
        loop = asyncio.get_running_loop()
        conn = _PretendClient(dict(client or {}))
        conn.loop = loop
        conn.executor = ThreadPoolExecutor(max_workers=4)
        conn.pubsubhub = PubSubHub(loop=loop, executor=conn.executor)
        session = Session(conn)
        conn.session = session
        session.apply_page_patch({"width": width, "height": height, "route": route})
        conn.send_message(Message(MessageAction.REGISTER_CLIENT, RegisterClientResponseBody(
            session_id=session.id, page_patch=session.get_page_patch(), error="")))
        token = _context_page.set(session.page)
        app = cls(conn, session, token)
        try:
            if main is not None:
                result = main(session.page)
                if asyncio.iscoroutine(result):
                    await result
            elif views:
                session.page.render_views(component, *args)
            else:
                session.page.render(component, *args)
            await app.settle()
            yield app
        finally:
            session.close()
            conn.executor.shutdown(wait=False, cancel_futures=True)
            _context_page.reset(token)
            context.disable_components_mode()

    async def settle(self, timeout: float = 2.0):
        """Wait until the app stops sending changes (every action does this for you)."""
        quiet, waited, last = 0, 0.0, -1
        while waited < timeout:
            await asyncio.sleep(0.01)
            waited += 0.01
            self._send_dismiss()
            if self._client.messages == last:
                quiet += 1
                if quiet >= 3:
                    break
            else:
                quiet, last = 0, self._client.messages
        self._raise_crash()

    def _raise_crash(self):
        """Turn the app's caught exception back into a test failure, with its traceback."""
        if self._client.crashes:
            report = self._client.crashes.pop(0)
            self._client.crashes.clear()
            raise AssertionError("The app crashed (a real window would show a red error screen):\n\n" + report)

    def _send_dismiss(self):
        """A closed dialog: the real client says "dismiss" once it's gone."""
        for dialog in list(self.page._dialogs.controls):
            if not dialog.open and dialog._i not in self._dismissed:
                self._dismissed.add(dialog._i)
                asyncio.ensure_future(self.session.dispatch_event(dialog._i, "dismiss", None))

    # --- what's on the screen -----------------------------------------------
    @property
    def views(self) -> list:
        """The page's views, bottom to top (components opened up)."""
        return [v for v in _flatten(self.page.views) if isinstance(v, ft.View)]

    @property
    def view(self) -> ft.View:
        """The view on top (the one you'd see)."""
        return self.views[-1]

    @property
    def route(self) -> str:
        return self.page.route

    @property
    def dialog(self):
        """The open dialog (AlertDialog, BottomSheet...), not counting SnackBars; or None."""
        found = [d for d in self.page._dialogs.controls if d.open and not isinstance(d, ft.SnackBar)]
        return found[-1] if found else None

    @property
    def snack(self) -> str | None:
        """The words of the newest SnackBar, or None if there hasn't been one."""
        bars = [d for d in self.page._dialogs.controls if isinstance(d, ft.SnackBar) and d.open]
        if not bars:
            return None
        words = [text_of(c) for c in _walk(bars[-1].content) if text_of(c)]
        return " ".join(words)

    def _roots(self, within=None):
        if within is not None:
            return [within]
        return [self.view, *[d for d in self.page._dialogs.controls if d.open]]

    def controls(self, within=None) -> list:
        """Every visible control on the screen (or inside `within`)."""
        found, seen = [], set()
        for root in self._roots(within):
            found.extend(_walk(root, seen))
        return found

    def texts(self, within=None) -> list[str]:
        """Every piece of text on the screen, in order. Handy in an assert message."""
        return [t for c in self.controls(within) if (t := text_of(c))]

    def find_all(self, *, text=None, containing=None, key=None, tooltip=None, icon=None,
                 label=None, type=None, within=None) -> list:
        """Controls that match EVERY filter given:
            text        exactly this text (a Text, or a button's label)
            containing  a regular expression found in the text
            key         the control's key
            tooltip     its tooltip
            icon        an ft.Icons value (an Icon, or a button with that icon)
            label       a TextField's label
            type        a control class, like ft.TextField
            within      look only inside this control (app.dialog, a Card you found...)
        """
        def ok(c):
            words = text_of(c)
            return ((text is None or words == text)
                    and (containing is None or (words is not None and re.search(containing, words)))
                    and (key is None or c.key == key)
                    and (tooltip is None or getattr(c, "tooltip", None) == tooltip)
                    and (icon is None or getattr(c, "icon", None) == icon
                         or getattr(getattr(c, "icon", None), "icon", None) == icon)
                    and (label is None or getattr(c, "label", None) == label)
                    and (type is None or isinstance(c, type)))
        return [c for c in self.controls(within) if ok(c)]

    def find(self, **how):
        """The ONE control that matches (see find_all). None or several is a test failure."""
        found = self.find_all(**how)
        if len(found) != 1:
            what = ", ".join(f"{k}={v!r}" for k, v in how.items() if k != "within")
            raise AssertionError(f"expected 1 control with {what}, found {len(found)}.\n"
                                 f"On screen: {self.texts(how.get('within'))}")
        return found[0]

    def exists(self, **how) -> bool:
        return bool(self.find_all(**how))

    def error_under(self, label: str) -> str | None:
        """The error shown under the TextField with this label (None if there's none)."""
        error = self.find(label=label, type=ft.TextField).error
        return error if error is None or isinstance(error, str) else text_of(error)

    # --- acting like a user ---------------------------------------------------
    async def tap(self, control=None, **how):
        """Tap a control (or the one find(**how) gives). The tap goes to the nearest
        control, it or one around it, that has an on_click (or on_select / on_change)."""
        control = control if control is not None else self.find(**how)
        target = control
        while target is not None:
            if getattr(target, "disabled", False):
                raise AssertionError(f"can't tap {text_of(control) or type(control).__name__}: it's disabled")
            for handler, event in (("on_click", "click"), ("on_select", "select"), ("on_tap", "tap")):
                if getattr(target, handler, None) is not None:
                    data = (not target.selected) if event == "select" else None
                    if event == "select":
                        self.session.apply_patch(target._i, {"selected": data})
                    await self.session.dispatch_event(target._i, event, data)
                    await self.settle()
                    return
            target = target.parent
        raise AssertionError(f"nothing to tap at {text_of(control) or type(control).__name__}: no on_click")

    async def enter_text(self, text: str, control=None, **how):
        """Replace a TextField's text, the way typing does: the value changes, then on_change."""
        field = control if control is not None else self.find(type=ft.TextField, **how)
        if getattr(field, "disabled", False) or getattr(field, "read_only", False):
            raise AssertionError(f"can't type into {field.label!r}: it's disabled or read-only")
        self.session.apply_patch(field._i, {"value": text})
        if field.on_change is not None:
            await self.session.dispatch_event(field._i, "change", text)
        await self.settle()

    async def submit(self, control=None, **how):
        """Press Enter in a TextField (its on_submit)."""
        field = control if control is not None else self.find(type=ft.TextField, **how)
        await self.session.dispatch_event(field._i, "submit", field.value)
        await self.settle()

    async def choose(self, value: str, control=None, **how):
        """Choose a segment of a SegmentedButton (by its value)."""
        bar = control if control is not None else self.find(type=ft.SegmentedButton, **how)
        self.session.apply_patch(bar._i, {"selected": [value]})
        await self.session.dispatch_event(bar._i, "change", [value])
        await self.settle()

    async def back(self):
        """The back arrow / back gesture: pop the top view."""
        await self.session.dispatch_event(self.page._i, "view_pop", {"route": self.view.route})
        await self.settle()

    async def wait_for(self, timeout: float = 3.0, **how):
        """Wait until a control that matches appears (for async work: a loading spinner, a reply)."""
        waited = 0.0
        while not self.exists(**how):
            if waited >= timeout:
                return self.find(**how)            # fails, and says what IS on the screen
            await asyncio.sleep(0.05)
            waited += 0.05
        return self.find_all(**how)[0]

    @property
    def client_calls(self) -> list[tuple[str, dict]]:
        """Every call the app made to the client, like ("push_route", {"route": "/items/A"})."""
        return list(self._client.calls)
