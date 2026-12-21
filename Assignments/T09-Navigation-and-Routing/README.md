<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T09-Navigation-and-Routing
name: T09-Navigation-and-Routing
title: Navigation and Routing
description: Routes, page.navigate and on_route_change; Flet's Router with route tables,
  layouts and outlets; path parameters and query strings; the view stack, deep links
  and the back button; tabs with their own stacks; sharing data between screens; login
  guards, modal routes and unsaved-changes checks; build a multi-screen application.
category: Assignments
date_due:
  month: 3
  day: 3
  year: 2027
  hour: 2359
```

</details>

# Module 09: Navigation and Routing

<center><img src="./images/progress-09.svg" width="600"></center>

**Practical application:** Multi-screen application

> **Time:** 4 hours
> **You need:** Module 05 (components, `use_state`, `use_effect`, observables, context), Module 06 (controlled inputs) and Module 08 (adaptive navigation). Module 08 switched screens with a `tab` number in state. This module gives every screen an address.

---

## Learning objectives

By the end of this module you can:

1. Explain what a **route** is, and what it gives an app that a `tab` number in state doesn't.
2. Navigate with `page.navigate()`, and react to route changes, first by hand, then with Flet's **Router**.
3. Write a **route table** with nested routes, index routes, layouts and a not-found screen.
4. Pass data in a route with **path parameters** and **query strings**, and handle routes that name things that don't exist.
5. Build a **view stack** with `manage_views=True`, and explain why the back arrow goes *up* while the browser goes *back*.
6. Combine **tabs** with a stack inside each tab.
7. Share data between screens with an observable model and **context**.
8. Protect screens with a **guard**, show a **modal route**, and stop the user losing **unsaved changes**.

---

## 1. Background

### 1.1 Why routes?

Module 08's Campus Mail kept the current screen in state: `tab = 2`. That works, but only the app knows about it:

| With a `tab` number                             | With a route (`/notes`)                                       |
| ----------------------------------------------- | ------------------------------------------------------------- |
| The browser's Back button leaves the app        | Back goes to the previous screen                              |
| A bookmark or shared link opens the first screen | A link opens **that** screen: a **deep link**                |
| A notification can't open "the chess club"      | It opens `/clubs/chess`                                       |
| Screens with ids need extra state (`selected`)  | The id is part of the address: `/clubs/chess`                 |

A **route** is a path that names a screen, like the path part of a web address. Every Flet page has one, `page.route`, and it starts as `"/"`. On the web it's the address in the browser's address bar. On desktop and mobile there's no address bar, but routes work the same way.

### 1.2 The parts of a route

```text
  /clubs/robotics/events/2?sort=date&from=home
  │└────┘ └──────┘ └────┘ └┘ └─────────────────┘
  │  segment  segment  ...      query string
  └ always starts with "/"
```

| Part             | Example                       | Says                                 |
| ---------------- | ----------------------------- | ------------------------------------ |
| Path             | `/clubs/robotics/events/2`    | **Which** screen, and which thing    |
| Segment          | `robotics`                    | One step of the path                 |
| Path parameter   | `:club_id` → `"robotics"`     | A segment that can vary (an id)      |
| Query string     | `?sort=date&from=home`        | **How** to show it: optional extras  |

Rule of thumb: if the screen makes no sense without it, it's in the path. If it's an optional setting (sorting, a filter, a search), it's in the query. A route with no query string must still work.

### 1.3 Routing by hand

Three pieces of the page:

| Piece                         | What it does                                                         |
| ----------------------------- | -------------------------------------------------------------------- |
| `page.route`                  | The current route                                                    |
| `page.navigate("/clubs")`     | Go to a route. Also takes a query: `page.navigate("/clubs", sort="name")` |
| `page.on_route_change`        | Fires on **every** change: `navigate`, the browser's Back/Forward, a typed address |

(`page.navigate` is the plain-function version of `await page.push_route(...)`, for ordinary click handlers.)

In a component, routing by hand looks like this:

```python
@ft.component
def App():
    page = ft.context.page
    route, set_route = ft.use_state(page.route)

    def subscribe():
        page.on_route_change = lambda e: set_route(e.route)
    ft.use_effect(subscribe, dependencies=[])   # once, after the first render

    parts = [p for p in route.split("?")[0].split("/") if p]
    if parts == []:                             return HomeScreen()
    if parts == ["clubs"]:                      return ClubsScreen()
    if len(parts) == 2 and parts[0] == "clubs": return ClubScreen(parts[1])
    return NotFoundScreen(route)
```

It works, and Example 01 does exactly this so you can see the moving parts. But with twenty screens, ids and nested paths, that if/elif chain becomes the hardest code in the app.

### 1.4 The Router

Flet 1.1 comes with a **Router** component. You describe the routes in a **route table**; the Router does the listening, matching and choosing:

```python
ROUTES = [
    ft.Route(index=True, component=HomePage),        # "/"
    ft.Route(path="clubs", component=ClubsPage),     # "/clubs"
    ft.Route(path="about", component=AboutPage),     # "/about"
]

ft.Router(ROUTES, not_found=NotFoundPage)
```

| `ft.Route(...)`                       | Meaning                                                              |
| ------------------------------------- | -------------------------------------------------------------------- |
| `path="clubs"`                        | Matches that segment. Children's paths are **relative** to the parent |
| `path="clubs/:club_id"`               | `:club_id` matches any one segment, and captures it                   |
| `index=True`                          | Matches the parent's path exactly (at the top: `"/"`)                 |
| `component=ClubsPage`                 | The component to draw. It's called with **no arguments**             |
| `children=[...]`                      | Nested routes                                                        |
| no `path`, with `children`            | A **layout**: matches whatever its children match (1.5)              |

You still navigate with `page.navigate(...)`. And inside the Router, components can ask about the route:

| Hook                              | Gives                                                           |
| --------------------------------- | --------------------------------------------------------------- |
| `ft.use_route_location()`         | The current path, e.g. `"/clubs/chess"`                         |
| `ft.use_route_params()`           | The path parameters, e.g. `{"club_id": "chess"}`                |
| `ft.is_route_active("/clubs")`    | `True` on `/clubs` and anything under it (`"/"` only exactly)   |
| `ft.use_route_outlet()`           | In a layout: the matched child, to place on screen              |
| `ft.use_view_path()`              | With a view stack: this view's own path (1.7)                   |

These hooks only work **inside** the Router. Anything that needs them, like navigation links that highlight the current page, must be drawn by a route component.

### 1.5 Layouts and outlets

Most screens share parts: navigation links, a header. A **layout route** draws them once:

```python
@ft.component
def Layout():
    return ft.Column([
        NavLinks(),                  # inside the Router, so is_route_active works
        ft.use_route_outlet(),       # the matched child page goes here
    ])

ROUTES = [ft.Route(component=Layout, children=[
    ft.Route(index=True, component=HomePage),
    ft.Route(path="clubs", component=ClubsPage),
])]
```

```text
  /clubs   →   Layout ─┬─ NavLinks
                       └─ outlet: ClubsPage
```

The `not_found` component is drawn **instead of** the whole table, so it doesn't get the layout. Give it its own way home.

### 1.6 Parameters, queries, and routes you can't trust

```python
ft.Route(path="clubs/:club_id", component=ClubPage)

@ft.component
def ClubPage():
    club_id = ft.use_route_params()["club_id"]       # always a str
    club = find_club(club_id)
    if club is None:
        return NoSuchClub(club_id)                    # never assume it exists
    ...
```

Query strings are built from keyword arguments and read from `page.query`:

```python
page.navigate("/clubs", sort="members", cat="Tech")   # → /clubs?sort=members&cat=Tech
ft.context.page.query.to_dict                         # {"sort": "members", "cat": "Tech"}
```

**Never trust a route.** It comes from outside your code: a link, a bookmark, something typed. `/clubs/knitting` and `?sort=banana` will happen. Look ids up and handle "not found"; check query values against the ones you allow, and fall back to a default.

> **The parameter trap (verified in Flet 1.1.4).** Going from `/clubs/chess` to `/clubs/robotics` matches the **same** route, so the Router keeps the same component, and its `use_state` values carry over to the new club. Give any child with its own state a key from the id: `RsvpCard(club, key=club.id)`. A new id is then a new component, which starts fresh.

### 1.7 The view stack

On a phone, opening a screen slides it in **on top** of the last one. Underneath is a **stack** of views. With `manage_views=True`, the Router builds it, one `ft.View` per level of the route:

```python
ROUTES = [
    ft.Route(path="/", component=HomeView, children=[
        ft.Route(path="clubs", component=ClubsView, children=[
            ft.Route(path=":club_id", component=ClubView),
        ]),
    ]),
]

@ft.component
def App():
    return ft.Router(ROUTES, manage_views=True)

@ft.component
def ClubsView():
    return ft.View(route=ft.use_view_path(), appbar=ft.AppBar(...), controls=[...])

page.render_views(App)          # render_VIEWS: the Router returns a list of Views
```

```text
  route /clubs/chess
  ┌─────────────────┐
  │ ← Chess Club    │   ClubView    (on top: what you see)
  ├─────────────────┤
  │ ← Clubs         │   ClubsView
  ├─────────────────┤
  │   Campus Clubs  │   HomeView    (bottom: no back arrow)
  └─────────────────┘
```

You get the app bar's **back arrow** on every view but the bottom one, plus Android's back button and iOS's swipe-back. Pressing back navigates to the view underneath; the Router handles `page.on_view_pop` for you.

**The stack follows the route table, not your history.** A view sits on its *parent route*:

- **Deep links build the whole stack.** Open `/clubs/chess/events/2` straight from Home, and its back arrow goes to `/clubs/chess`, a screen you never visited.
- **Up and Back are different.** The app bar's arrow goes **up** the route table. The browser's Back button goes **back** through history, to where you were. Each arrow press is a navigation too, so it adds to the browser's history.
- **A top-level route is alone in the stack**, with no back arrow. That suits screens that replace everything, like a login screen. A screen that should have a back arrow must be a **child** of the screen under it.

### 1.8 Tabs, each with its own stack

Most phone apps have tabs at the bottom and a stack inside each tab. Make each tab's root a top-level route, and nest its screens under it:

```python
ROUTES = [
    ft.Route(path="/",      component=DiscoverView, children=[ft.Route(path="clubs/:club_id", component=ClubView)]),
    ft.Route(path="mine",   component=MineView,     children=[ft.Route(path=":club_id", component=ClubView)]),
    ft.Route(path="search", component=SearchView,   children=[ft.Route(path=":club_id", component=ClubView)]),
]
```

Each view shows the same `TabBar` component, which works out the selected tab from the route. The same `ClubView` can appear in every tab's stack; its back arrow goes to whichever tab it's in.

Material and iOS apps also remember **where you were** in each tab: switch away and back, and you're on the same screen. Example 05 keeps the last route of each tab in the model and goes there when the tab is tapped. Tapping the tab you're already on goes to its root.

(The other option is one layout route with `outlet=True` that draws the tab bar once around every tab. It suits apps without a stack inside the tabs, such as a desktop app with a sidebar.)

### 1.9 Sharing data between screens

A route component is called with **no arguments**, so `App` can't pass it props. Shared data (who's signed in, the basket, joined clubs) goes in an **observable model**, provided with **context** around the Router (both from Module 05):

```python
ClubsContext = ft.create_context(None)

@ft.component
def App(state):
    return ClubsContext(state, lambda: ft.Router(ROUTES, manage_views=True))

@ft.component
def ClubView():
    state = ft.use_context(ClubsContext)       # any screen, any depth
    ...
    state.joined = state.joined + (club.id,)   # every screen that reads it updates
```

This is also what keeps data safe while you move around. A screen's own `use_state` is gone when the screen leaves the stack. The model isn't.

### 1.10 Guards

A **guard** keeps people out of screens they can't use yet, usually because they aren't signed in. Send them to the login screen, and say where they were going:

```text
  /account  →  /login?next=/account  →  (sign in)  →  /account
```

```python
def use_require_login():
    """A custom hook: an ordinary function that calls hooks."""
    session = ft.use_context(SessionContext)
    location = ft.use_route_location()

    def check():
        if session.user is None:
            ft.context.page.navigate("/login", next=location)
    ft.use_effect(check, dependencies=[session.user])   # navigating is a side effect
    return session.user
```

Two rules:

- **Navigate in `use_effect` or a handler, never while rendering.** Rendering should only describe the screen.
- **Check `next` before you use it.** Someone could share `/login?next=https://evil.example`, and your app would send a freshly signed-in user to a fake site. This is an **open redirect**. Only accept paths inside your app: they start with one `/`, and contain no `//`, `://` or backslash.

### 1.11 Modal routes

Some screens are a short task that you finish or cancel: compose a message, book a ticket. They slide **up** with a ✕ instead of a back arrow:

```python
ft.Route(path="book", component=BookView, modal=True)      # in the route table
ft.View(..., fullscreen_dialog=True)                       # in BookView
```

Make the modal a **child** of the screen it belongs to (`/events/:event_id/book`). Closing it with ✕ then always returns to that screen, even after a deep link.

### 1.12 Unsaved changes

Press back halfway through editing, and the edits are gone. A view can refuse to be popped and ask first:

```python
async def asked(e):                    # back was pressed while dirty
    set_asking(True)                   # show our own "Discard?" dialog
    await e.control.confirm_pop(False) # and stay, for now

ft.View(..., can_pop=not dirty, on_confirm_pop=asked)
```

The dialog's "Discard" button then navigates away itself. Why answer `False` at once instead of waiting for the user's choice inside `on_confirm_pop`? Flet only waits a short time for `confirm_pop`, then cancels the pop anyway. Two more things, both verified in Flet 1.1.4:

- If the user dismisses the dialog by tapping outside it, its `on_dismiss` must reset your `asking` state. Otherwise the next press changes nothing and no dialog appears.
- The browser's own Back button changes the route **directly** and skips this check. If a draft really matters, keep it in the model, not the screen.

### 1.13 Web, desktop and mobile

| Where          | Address bar | Back                                      | Deep links                              |
| -------------- | ----------- | ----------------------------------------- | --------------------------------------- |
| Web            | Yes         | Browser Back/Forward, app bar arrow       | Any typed or shared address             |
| Desktop        | No          | App bar arrow                             | None by default                         |
| Android / iOS  | No          | System back button / swipe, app bar arrow | From links and notifications (Module 19) |

Test routing in a browser (`flet run --web ...`): the address bar shows every route, and you can type one to test a deep link.

### 1.14 New tools in this module

| Tool                                                                | What it's for                                                  |
| ------------------------------------------------------------------- | -------------------------------------------------------------- |
| `page.route`, `page.on_route_change`                                | The current route, and every change to it                      |
| `page.navigate(route, **query)` / `await page.push_route(...)`      | Go to a route                                                  |
| `page.query.to_dict`                                                | The query string as a dict of strings                          |
| `ft.Router(routes, not_found=…, manage_views=…)`                    | Match the route against a table and draw the result            |
| `ft.Route(path=…, index=…, component=…, children=…, modal=…, outlet=…)` | One entry in the route table                                |
| `ft.use_route_params()`, `ft.use_route_location()`, `ft.is_route_active()` | Ask about the route, inside the Router                  |
| `ft.use_route_outlet()`                                             | In a layout: where the matched child goes                      |
| `ft.use_view_path()`                                                | A view's own path, for `ft.View(route=...)`                    |
| `page.render_views(App)`                                            | Render a list of Views (the stack)                             |
| `ft.View(fullscreen_dialog=…, can_pop=…, on_confirm_pop=…)`         | Modal views, and asking before a pop                           |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_routes_by_hand.py`. Run them in a browser too, with `flet run --web examples/01_routes_by_hand.py`, to see the address bar and try Back, Forward and typed addresses.

| #   | File                                                                       | Topic                                                                 |
| --- | -------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| —   | [`examples/clubs.py`](examples/clubs.py)                                   | Shared data for 01–06 (`python examples/clubs.py` checks it)          |
| 01  | [`examples/01_routes_by_hand.py`](examples/01_routes_by_hand.py)           | `page.route`, `navigate`, `on_route_change`, and an if/elif chain     |
| 02  | [`examples/02_router.py`](examples/02_router.py)                           | The Router: a route table, a layout, active links, not found          |
| 03  | [`examples/03_params_and_query.py`](examples/03_params_and_query.py)       | Path parameters, query strings, bad values, and the parameter trap    |
| 04  | [`examples/04_view_stack.py`](examples/04_view_stack.py)                   | `manage_views`: the stack, deep links, up vs back                     |
| 05  | [`examples/05_tabs_with_stacks.py`](examples/05_tabs_with_stacks.py)       | Tabs with a stack each, shared data through context                   |
| 06  | [`examples/06_guards_and_modals.py`](examples/06_guards_and_modals.py)     | A login guard, a modal route, an unsaved-changes check                |
| 07  | [`examples/07_multi_screen_app.py`](examples/07_multi_screen_app.py)       | **Campus Events**: a multi-screen app                                 |

---

### Example 01: Routes by hand

Campus Clubs with three kinds of screen, chosen by an if/elif chain on the route. The grey bar at the top shows the route, some shortcut buttons, and the last five routes you visited.

- In a browser, click around, then use Back and Forward. The "visited" list grows with every change: `on_route_change` fires for them all.
- Type `/clubs/film`, then `/clubs/knitting`, into the address bar. The second is a club that doesn't exist.
- Read `screen_for()`. Imagine it with twenty screens.

---

### Example 02: The Router

The same app with a route table. `Layout` draws the navigation links and puts the matched page in its outlet. Each `NavLink` asks `is_route_active()` whether to highlight itself.

- Compare `ROUTES` with Example 01's `screen_for()`. They say the same thing.
- Visit `/nope`. The not-found page has no navigation links: it replaces the whole table, layout included.
- `AboutPage` shows `use_route_location()`.

---

### Example 03: Parameters and query strings

A club list you can sort and filter, and a page per club. The grey bar shows the route, the parameters and the query.

- Pick a sort and a category, and watch the address change (`/clubs?sort=members&cat=Tech`). Copy it into a new tab: the same list appears.
- Try the shortcut `/clubs?sort=banana`. `read_query()` falls back to the default.
- Open a club, tick "Going" on **both** RSVP cards, and press **Next club**. The card without a key is still ticked, on a club you never picked. The card with `key=club.id` starts fresh (1.6).

---

### Example 04: The view stack

Clubs and their events, four levels deep, as a stack of views. Every view's footer shows its own path and the current route.

- Browse Home → Clubs → a club → an event, then use the back arrow to return.
- From Home, press **Jump to the blitz tournament**. Its back arrow goes to the Chess Club, which you never opened. Then try the browser's Back on the event instead: it returns Home (1.7).
- Compare `/about` (a child of `/`, with a back arrow) with `/help` (top level, alone).
- Try a missing event: the "No such event" screen is still in the stack, with a way back.

---

### Example 05: Tabs, each with its own stack

Discover, My clubs and Search tabs, each with its own stack, sharing one observable `ClubsState` through context.

- Join a club in Discover. My clubs and the badge update immediately: the model changed, and every screen reading it re-rendered.
- Type in Search, switch tabs and come back. The text is still there, because it's in the model.
- Open a club in My clubs, switch to Discover, then back to My clubs. You're on that club again. Tap My clubs once more to go to its root.
- Notice the same `ClubView` in three places in `ROUTES`.

---

### Example 06: Guards, modals and unsaved changes

- **Guard:** press **My account** while signed out. The address becomes `/login?next=/account`; sign in and you're taken there.
- **Bad link:** press the `?next=https://evil.example` button. `safe_next()` ignores it. Run `python examples/06_guards_and_modals.py --test` to see `safe_next()`'s checks.
- **Modal:** **Suggest a club** slides up with a ✕. Send one and it appears on Home.
- **Unsaved changes:** My account → Edit bio, change the text, and press the back arrow. Try "Keep editing", tapping outside the dialog, and "Discard".

---

### Example 07: Campus Events (practical application)

Browse events, book tickets and show them at the door, across three tabs:

```text
  Events    /                         ─┐
            /events/:event_id          │ stack
            /events/:event_id/book     ┘ modal, needs sign-in
  Tickets   /tickets                  ─┐ needs sign-in
            /tickets/:ticket_id        ┘
  Profile   /profile
            /login?next=…              alone
```

- Read `ROUTES` at the bottom of the file first: it's the map of the app.
- Open Salsa Night and book it while signed out. The guard sends you to sign in and brings you back to the booking. Book all four places, then look at the event again: sold out.
- Filter the list by category, and notice the query in the address bar.
- Close a booking with ✕: you're back on the event.
- In a browser, try deep links: `/events/jazz/book`, `/tickets`, `/events/nope`, `/whatever`.
- Everything shared (signed-in user, tickets, seats left, each tab's last route) is in the `Store`, provided by context.

---

## 3. Common mistakes

| Symptom                                                         | Cause                                                                                  | Fix                                                                                     |
| --------------------------------------------------------------- | -------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| A screen never changes after `page.navigate`                    | Nothing listens to `on_route_change`                                                   | Use `ft.Router`, or subscribe in a `use_effect`                                         |
| `use_route_params()` returns `{}`                               | Called outside the Router (for example, in `App`)                                      | Call it in a route component, or a component drawn by one                               |
| A route component's arguments are missing                       | Route components are called with no arguments                                          | Read params with hooks; share data through context                                      |
| A screen shows "not found"                                      | The route is missing, or nested under the wrong parent (child paths add to the parent's) | Check `ROUTES` against the path, one level at a time                                    |
| A screen has no back arrow                                      | It's a top-level route: alone in the stack                                             | Nest it under the screen it should return to                                            |
| The back arrow goes to an unexpected screen                     | The stack follows the route table, not history                                         | Nest routes the way the user should move **up**                                         |
| State carries over when moving from one id to the next          | Same route, same component                                                             | `key=` the id on the child with state                                                   |
| The app crashes on `/clubs/knitting`                            | Assumed the id exists                                                                  | Look it up; show a "not found" screen                                                   |
| A crash or odd list on `?sort=banana`                           | Trusted the query                                                                      | Check against allowed values; default otherwise                                         |
| A link goes to `/rooms/:room_id`                                | The pattern was used as a path                                                         | Fill parameters in (`build_path`, or an f-string)                                       |
| A redirect happens several times, or loops                      | Navigated during render (a component can render many times)                            | Navigate in `use_effect` or a handler                                                   |
| After signing in, the user lands on another site                | Followed `?next=` without checking it                                                  | Only accept paths inside the app (`safe_next`)                                          |
| Back with unsaved changes asks once, then never again           | Dialog dismissed by tapping outside; `asking` still `True`                             | `on_dismiss` resets it                                                                  |
| Unsaved changes lost on the browser's Back                      | Browser Back changes the route directly, skipping `on_confirm_pop`                     | Keep important drafts in the model                                                      |
| A garbled screen with `manage_views=True` (views inside a view)  | `page.render` put the Router's **list** of Views inside one View                       | `page.render_views(App)`                                                                |
| Tab-only state (a search box) resets when switching tabs        | The screen left the stack, and its state went with it                                  | Keep it in the model                                                                    |

---

## 4. Exercise: Museum guide

**Goal:** a phone guide for a small museum. Visitors browse rooms and exhibits, or type the code printed on a wall label to jump straight to an exhibit.

```text
  /                                       /rooms/b                       /rooms/b/exhibits/2
  ┌──────────────────────────┐            ┌──────────────────────┐       ┌──────────────────────────┐
  │ Museum guide          ★1 │            │ ← Renaissance        │       │ ← Lady with an Ermine  ☆ │
  │ Museum                   │            │ Museum › Renaissance │       │ Museum › Renaissance ›   │
  │ [Code on the label] [Go] │  ───────▶  │ Floor 2              │ ────▶ │   Lady with an Ermine    │
  │ Rooms                    │            │ B-1 Vitruvian Man    │       │ B-2 · Leonardo · c. 1490 │
  │  🏛 Ancient World      › │            │ B-2 Lady with an ... │       │ [▶ Audio guide · 1:50 ]  │
  │  🎨 Renaissance        › │            │ B-3 Printing press ★ │       │ [← Previous] [Next →]    │
  └──────────────────────────┘            └──────────────────────┘       └──────────────────────────┘
          type "b-2" + Go  ─────────────────────────────────────────────────────▶  (back goes to the room)
```

Start from [`exercise/museum_guide.py`](exercise/museum_guide.py). It **runs as it is**, with red TODO labels. Tapping a room shows "Nothing lives at /rooms/:room_id" until you finish A3 and B1: that's your unfinished `build_path` talking.

Flet's Router does its own matching. Your Part A functions are for what it doesn't do: building links, breadcrumbs and reading codes.

### Part A: Route helpers, without a screen

| TODO | What                                                                                                       |
| ---- | ---------------------------------------------------------------------------------------------------------- |
| A1   | `split_path(path)`: the segments, ignoring a `?query` and empty parts                                      |
| A2   | `match_path(pattern, path)`: `{"room_id": "b"}` if the path fits the pattern, else `None`                   |
| A3   | `build_path(pattern, **params)`: fill a pattern in (`KeyError` if a parameter is missing; values quoted)   |
| A4   | `stack_for(path)`: the prefixes of the path that are screens, bottom first: the stack, and the breadcrumbs |
| A5   | `parse_code(text)`: `"B-2"` → `("b", "2")`; anything that isn't a code → `None`                            |

```bash
python exercise/museum_guide.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The app

```bash
flet run exercise/museum_guide.py
flet run --web exercise/museum_guide.py     # to try typed addresses and Back
```

| TODO | What                                                                       | Skills                                                    |
| ---- | -------------------------------------------------------------------------- | --------------------------------------------------------- |
| B1   | `make_routes()`: the nested route table                                    | Route tables, the stack follows nesting (Example 04)      |
| B2   | `RoomView`: one room's exhibits, or "not found"                            | `use_route_params`, never trust a route, `build_path`     |
| B3   | `ExhibitView`: an exhibit, a favourite star, previous/next, the audio guide | Params from two levels, context, **the parameter trap**  |
| B4   | `Breadcrumbs`: Museum › Room › Exhibit, each crumb a link                   | `use_route_location`, `stack_for`, `crumb_title`          |
| B5   | `CodeJump`: type a code, go to the exhibit                                 | Module 06 input + error, `parse_code`, deep links         |

The museum data, the `Store` (favourites, provided by context), `crumb_title()`, `AudioGuide`, `HomeView`, `FavouritesView`, `NotFound` and `App` are provided. Read them first.

### What to submit

1. `museum_guide.py`
2. The output of `python exercise/museum_guide.py --test` (10/10)
3. Three screenshots: the Renaissance room; exhibit B-2 with its breadcrumbs; the code box showing an error for `Z-9`
4. Short answers:
   - **a.** Type `D-4` on Home and press Go, then press the app bar's back arrow. Where do you land, and why there and not Home?
   - **b.** Start the audio guide on B-1 and press Next. What should happen, and what one argument makes it happen? What did you see without it?
   - **c.** Visit `/rooms/z` and `/rooms/b/exhibits/9` in a browser. What does each show, and which line of your code decides it?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Room → exhibit → back arrow → room → back arrow → Home, with breadcrumbs on every screen
- [ ] Breadcrumbs: every crumb but the last navigates; the last is bold
- [ ] A valid code (any case, with or without the dash) opens the exhibit, and back goes to its room
- [ ] An invalid code shows an error in the field, and typing clears it
- [ ] Unknown rooms and exhibits show a "not found" screen, not a crash
- [ ] The star toggles; the room list and Favourites show it; Home's badge counts it
- [ ] Previous/Next move within the room, are disabled at the ends, and stop the audio guide
- [ ] Every link is built with `build_path`: no hand-written `"/rooms/" + ...` in Part B
- [ ] Written answers

**Stretch (optional):**
- **Remember the code box:** after a bad code, keep the text in the model so it's still there when you come back to Home.
- **A search route:** `/search?q=leonardo` lists matching exhibits. Put the search text in the query, so a search can be bookmarked.
- **Tabs:** turn Home and Favourites into two tabs with their own stacks (Example 05), so an exhibit opened from Favourites goes back to Favourites.

---

## 5. Review questions

1. Name three things a route gives an app that a `tab` number in state doesn't.
2. In `/clubs/film/events/2?from=home`, which parts are path parameters, and which is the query string? Which would you put where, and why?
3. What does `page.on_route_change` fire for, besides `page.navigate()`?
4. Why does Flet's Router call route components with no arguments? How do screens share data, then?
5. What is a layout route? Why can't the not-found page use it?
6. Going from `/clubs/chess` to `/clubs/robotics`, a checkbox stays ticked. Explain why, and fix it.
7. With `manage_views=True`, a deep link opens `/clubs/chess/events/2`. What's in the stack, and where does the back arrow go? Where does the browser's Back button go?
8. Why must a guard navigate in `use_effect`, not while rendering? What could go wrong if it followed any `?next=`?
9. When is a modal route better than a normal one? Why make it a child of the screen it belongs to?
10. `on_confirm_pop` protects unsaved changes from the back arrow. Name a way the user can still lose them, and how you'd protect against it.

---

## 6. Key terms

| Term                    | Meaning                                                                                       |
| ----------------------- | --------------------------------------------------------------------------------------------- |
| **Route**               | A path naming a screen, like `/clubs/chess`                                                   |
| **Navigation**          | Moving between screens; in Flet, changing the route                                           |
| **Route table**         | The list of routes and the component for each                                                 |
| **Router**              | The component that matches the route against the table and draws the result                   |
| **Segment**             | One part of a path between slashes                                                            |
| **Path parameter**      | A segment that varies, declared as `:name`                                                    |
| **Query string**        | Optional `key=value` pairs after a `?`                                                        |
| **Index route**         | A route that matches its parent's path exactly                                                |
| **Layout route**        | A route with no path that draws shared parts around its children                              |
| **Outlet**              | The place in a layout where the matched child is drawn                                        |
| **View stack**          | The screens on top of each other, with the visible one on top                                 |
| **Deep link**           | A link that opens a screen inside the app directly                                            |
| **Up / Back**           | Up: to the parent screen (app bar arrow). Back: to the previous screen in history             |
| **Guard**               | A check that sends the user elsewhere (usually to sign in) before showing a screen            |
| **Open redirect**       | A bug where an app sends users to any address given in a link                                 |
| **Modal route**         | A screen for a short task that slides up, with a ✕ to close                                   |
| **Custom hook**         | An ordinary function that calls hooks, so components can share the logic                     |

---

## 7. Completion checklist

- [ ] Ran Example 01 in a browser, used Back and Forward, and typed an address
- [ ] Compared Example 02's `ROUTES` with Example 01's `screen_for()`
- [ ] Saw the RSVP card without a key keep its tick in Example 03
- [ ] Used Example 04's deep link, and compared the back arrow with the browser's Back
- [ ] Watched Example 05 remember each tab's screen and search text
- [ ] Hit the guard, the modal and the unsaved-changes dialog in Example 06
- [ ] Booked Salsa Night until it sold out in Example 07
- [ ] Exercise submitted

**Next:** [Module 10: Lists and dynamic content](../T10-Lists-and-Dynamic-Content/). The clubs and events here were short, fixed lists; next come long lists that grow, shrink, scroll and update.

## References

- [Flet: Navigation and routing](https://docs.flet.dev/cookbook/navigation-and-routing/)
- [Flet: Router (cookbook)](https://docs.flet.dev/cookbook/router/)
- [Flet: `Router`](https://docs.flet.dev/controls/router/)
- [Flet: `View`](https://docs.flet.dev/controls/view/)
- [Flet: `Page` (`route`, `on_route_change`, `push_route`)](https://docs.flet.dev/controls/page/)
- [Flet: `QueryString`](https://docs.flet.dev/types/querystring/)
- [Android Developers: Principles of navigation (Up vs Back, deep links)](https://developer.android.com/guide/navigation/principles)
- [Material Design 3: Navigation bar](https://m3.material.io/components/navigation-bar/overview)
- [MDN: History API](https://developer.mozilla.org/en-US/docs/Web/API/History_API)
- [OWASP: Unvalidated redirects and forwards](https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html)
