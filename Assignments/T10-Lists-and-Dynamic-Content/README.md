<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T10-Lists-and-Dynamic-Content
name: T10-Lists-and-Dynamic-Content
title: Lists and Dynamic Content
description: Lists built from data; ListView, Column and GridView; empty states; keys
  and why lists need them; adding, editing and deleting with immutable updates and
  Undo; search, sort and group; jumping to a section; swipe to dismiss and drag to
  reorder; grids and loading more as you scroll; build a contact manager.
category: Assignments
date_due:
  month: 3
  day: 8
  year: 2027
  hour: 2359
```

</details>

# Module 10: Lists and Dynamic Content

<center><img src="./images/progress-10.svg" width="600"></center>

**Practical application:** Contact manager

> **Time:** 4 hours
> **You need:** Module 05 (components, `use_state`, new values instead of changed ones), Module 06 (forms and validation) and Module 09 (the Router, and sharing a Store through context). So far, lists have been short and fixed. This module's lists are long, and they grow, shrink, reorder and scroll.

---

## Learning objectives

By the end of this module you can:

1. Build a list on screen from a list of **data**, and choose between `ListView`, `Column` and `GridView`.
2. Give every list an **empty state**.
3. Explain what a **key** does, why a list needs one, and what makes a good one.
4. **Add, edit and delete** items by making new tuples, and offer **Undo** instead of "Are you sure?".
5. **Search, sort and group** a list without changing the data, with search that ignores case and accents, and highlights what matched.
6. **Jump** to a section of a long list.
7. Let users **swipe** a row away and **drag** rows into a new order.
8. Show a **grid**, and **load more** items as the user scrolls.

---

## 1. Background

### 1.1 A list is data, drawn

Every list on a phone (contacts, messages, songs, orders) is the same idea: a list of **data** in your program, drawn as **rows** on the screen.

```text
   data (in state)                    what you see
   ─────────────────────────          ──────────────────────────
   Contact(1, "Ada", "Patel")   ──▶   (AP)  Ada Patel
   Contact(2, "Ben", "Haddad")  ──▶   (BH)  Ben Haddad
   Contact(3, "Chloé", ...)     ──▶   (CC)  Chloé Castillo     ★
```

In code, that arrow is a list comprehension:

```python
rows = [ContactRow(c) for c in contacts]
ft.ListView(controls=rows, expand=True)
```

The data is the truth. The rows are only a picture of it. To change the list, you never reach into the controls to add or remove one. You change the **data** (in state), and the component draws the rows again. That idea from Module 05 runs through this whole module: deleting a contact means making a new tuple without it, and sorting means making a sorted copy.

### 1.2 `ListView`, `Column` or `GridView`?

| Control                         | Builds rows                         | Use it for                                    |
| ------------------------------- | ----------------------------------- | --------------------------------------------- |
| `ft.Column(scroll=AUTO)`        | All of them, even those off screen  | Short lists, forms, a few dozen sections      |
| `ft.ListView()`                 | Only the rows scrolled into view    | Long lists                                    |
| `ft.GridView(max_extent=120)`   | Only the tiles scrolled into view   | Photos, cards, anything in columns            |

`ListView` and `GridView` build their rows **lazily**: the device lays out the rows you can see, plus a few around them, and builds the others as you scroll. A `ListView` (or `Column`) needs a height to scroll in. Usually that comes from `expand=True`.

Lazy building saves work **on the device**, not in Python. Your component still creates a control for every item, and Flet still sends them all to the screen. In Example 01 on one laptop, building and sending 5,000 rows took about a second, in a `ListView` and in a `Column` alike: the `ListView`'s gain is that the device lays out a screenful instead of all 5,000. A second is a long wait. For really big data, don't show it all: let people **search** it (Example 04), or load it **a page at a time** (Example 06).

> **Tip:** when every row is the same height, `ft.ListView(item_extent=72)` (or `first_item_prototype=True`) lets the list skip measuring rows, so it scrolls even more smoothly.

### 1.3 Empty states

A list can be empty, and a blank screen looks broken. There are three different empty states, and each needs its own words:

| When                       | Say                                    | Offer                         |
| -------------------------- | -------------------------------------- | ----------------------------- |
| First use: nothing yet     | "No contacts yet"                      | **+ Add a contact**           |
| Everything was removed     | "Nobody left"                          | Undo, or bring the samples back |
| A search found nothing     | "No one matches 'xyz'"                 | **Clear search**              |

An icon, one line that says what happened, and one button that says what to do next.

### 1.4 Keys: which row is which?

When the list changes, Flet compares the new rows with the old ones and updates the screen. Rows can have **state of their own**: a ticked checkbox, an open "details" panel, text half-typed into an edit box. That state has to go with the right item.

Without help, Flet matches new rows to old rows **by position**: the first new row takes over the first old row's state, and so on. That's fine while items only change in place. As soon as you add, remove or move items, it goes wrong:

```text
   before                         remove Ada                     with key=contact.id
   [✓] Ada Patel                  [✓] Ben Haddad   ← wrong!      [ ] Ben Haddad
   [ ] Ben Haddad      ──────▶    [ ] Chloé Castillo             [ ] Chloé Castillo
   [ ] Chloé Castillo
```

Ben "inherits" Ada's tick because he moved into her position. A **key** tells Flet which item each row is for, so it matches rows by key instead:

```python
[InviteRow(c, key=c.id) for c in people]
```

A good key is:

- **unique** within the list: two rows must never share one;
- **stable**: the same item has the same key every time the list is drawn.

| Candidate                     | Good key?                                                    |
| ----------------------------- | ------------------------------------------------------------ |
| `contact.id`                  | ✅ Unique and never changes                                   |
| The position (`i` from `enumerate`) | ❌ Changes when the list does. It's the same as no key    |
| `contact.name`                | ❌ Two people can share a name, and names get edited          |
| A random number               | ❌ New every render, so every row starts fresh every time     |

Put the key on the **outermost** control of each item: the component, or the `Dismissible` around it. Example 02 lets you see all of this. Module 09 used the same tool to reset state when the route's id changed.

### 1.5 Changing a list without changing it

Module 05 showed that a state setter compares the old value with the new one. A list changed in place looks "the same", so nothing redraws. Every change makes a **new** tuple instead:

| Change         | New tuple                                                                      |
| -------------- | ------------------------------------------------------------------------------ |
| Add at the end | `items + (new,)`                                                               |
| Add at the top | `(new,) + items`                                                               |
| Edit one       | `tuple(replace(c, phone=p) if c.id == cid else c for c in items)`              |
| Delete one     | `tuple(c for c in items if c.id != cid)`                                       |
| Put one back   | `items[:i] + (item,) + items[i:]`                                              |
| Move one       | `l = list(items); l.insert(new, l.pop(old)); tuple(l)`                         |

The contacts are **frozen** dataclasses, so `contact.phone = "..."` raises an error. `dataclasses.replace(contact, phone="...")` makes a copy with one field changed. Frozen data can't be changed by accident, behind the screen's back.

These helpers are plain functions, so you can test them without a screen. Several examples have a `--test` option that does exactly that.

### 1.6 Undo beats "Are you sure?"

People press "Yes" on confirmation dialogs without reading them. Phone apps delete at once and offer **Undo** for a few seconds instead:

```python
page.show_dialog(ft.SnackBar(
    content=ft.Text(f"Deleted {contact.name}"),
    action="Undo",
    on_action=undo,
))
```

Undo needs two things: **where** the item was (save the index before deleting it), and a way to put it back that doesn't trust old data.

That second point catches everyone. The `undo` function runs **later**, perhaps after other changes. If it uses the `contacts` variable it captured when you pressed Delete, it puts back that whole old list, and loses everything since. Pass the setter a **function** instead. Flet calls it with the list as it is **now**:

```python
set_contacts(lambda current: current[:index] + (contact,) + current[index:])
```

This is called an **updater function**. Use one whenever a change might run after other changes: Undo, timers, anything after an `await`. Make it harmless to run twice, too: check that the item isn't already back. Module 11 covers SnackBars and dialogs in depth.

### 1.7 Search, sort and group: derive, don't store

The list on screen is **derived** from the data. Filter it, sort it, group it, then draw it:

```text
   query, sort_by     (state: what the user chose)
        │
        ▼
   shown  = sorted(c for c in contacts if matches(c, query))     (derived)
   groups = group_by_initial(shown)                              (derived)
```

There's no "filtered list" in state, so it can never get out of step with the data.

**Search that forgives.** People type "chloe" for "Chloé" and "MUNOZ" for "Muñoz". Fold both sides to lower case without accents, then require every word of the query, in any order:

```python
def fold(text):
    decomposed = unicodedata.normalize("NFKD", text.casefold())   # "é" → "e" + accent mark
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))

def matches(contact, query):
    haystack = fold(f"{contact.name} {contact.phone} {contact.group}")
    return all(word in haystack for word in fold(query).split())
```

**Show why it matched.** A `Text` can be made of several `TextSpan`s, each with its own style:

```python
ft.Text(spans=[ft.TextSpan("Hiro "), ft.TextSpan("Muñ", style=HIT), ft.TextSpan("oz")])
```

**Group.** `itertools.groupby` groups **neighbours** with the same key, so sort first, then group:

```python
[(letter, list(people)) for letter, people in groupby(sorted_contacts, key=first_letter)]
```

**`use_memo`.** `ft.use_memo(fn, [query, sort_by])` keeps the last result and only runs `fn` again when `query` or `sort_by` changes. For 40 contacts it makes no difference. For 40,000 it saves real work on every render.

### 1.8 Jumping to a section

A long A–Z list needs a way to jump to "M". Give each section header a **scroll key**, and call `scroll_to` on the scrolling control:

```python
ft.Container(key=ft.ScrollKey("M"), content=ft.Text("M"))     # the header
await column_ref.current.scroll_to(scroll_key="M", duration=300)
```

This works in a `Column(scroll=...)`. It does **not** work in a `ListView` or `GridView`: they build rows lazily, so a header far down may not exist yet and can't be found. With a `ListView`, scroll by distance instead (`scroll_to(offset=...)`), or use a `Column` when the list is a few hundred rows.

To call `scroll_to`, you need the control itself: `ref = ft.use_ref(None)`, then `ft.Column(ref=ref, ...)`, then `ref.current`.

### 1.9 Swipe and reorder

**Swipe to dismiss.** Wrap a row in `ft.Dismissible`:

```python
ft.Dismissible(
    key=c.id,                                   # required
    content=row,
    background=...,                             # behind the row, swiping right
    secondary_background=...,                   # swiping left
    dismiss_direction=ft.DismissDirection.END_TO_START,   # optional: left only
    on_confirm_dismiss=ask,                     # optional: may it go?
    on_dismiss=gone,                            # it went: remove it from the DATA
)
```

- `e.direction` says which way: `START_TO_END` is a swipe right, `END_TO_START` a swipe left. Apps often give the two different jobs (archive and delete).
- In `on_confirm_dismiss`, answer `await e.control.confirm_dismiss(False)` to spring the row back, or `True` to let it go.
- In `on_dismiss`, **remove the item from the data**. If you don't, the row stays collapsed to nothing while the data still has the item, with no error.

**Drag to reorder.** `ft.ReorderableListView(on_reorder=...)` lets users drag rows by a handle. `e.old_index` and `e.new_index` say where it moved from and to. Flet has **already adjusted** `new_index` for the gap the row left, so the move is just:

```python
items.insert(e.new_index, items.pop(e.old_index))
```

By default the list draws its own handles on the right, **on top of** any `trailing` icon. To place the handle yourself, set `show_default_drag_handles=False` and put an `ft.ReorderableDragHandle(content=ft.Icon(...))` in the row. Rows need keys here too.

On desktop and web, "swipe" with a mouse by click-dragging sideways.

### 1.10 Grids and loading more

`ft.GridView(max_extent=120)` fits as many 120-pixel columns as the width allows: 3 on a phone, more on a tablet (Module 08). `child_aspect_ratio` is each tile's width divided by its height, and `spacing` / `run_spacing` set the gaps.

A real server sends a long list a **page** at a time. The list asks for the next page when you scroll near the bottom: **infinite scroll**.

```python
async def scrolled(e: ft.OnScrollEvent):
    if e.pixels >= e.max_scroll_extent - 300:      # within 300 px of the end
        await load_more()

ft.ListView(on_scroll=scrolled, scroll_interval=50, ...)
```

Three things make or break it:

1. **A guard.** Scroll events keep arriving while a page loads. Without a guard, the same page is fetched several times. Use a ref (`busy = ft.use_ref(False)`), because a handler reads a ref's *current* value, while a state variable holds the value from an older render.
2. **Count in a ref, append with an updater**, so a late event can't ask for the same page twice.
3. **Say what's happening** at the bottom: a spinner while loading, and "That's everyone" at the end.

If the first page doesn't fill the screen, nothing can scroll, so `on_scroll` never fires. Load enough to fill it, or add a "Load more" button. Module 12 fetches real pages from a server.

### 1.11 New tools in this module

| Tool                                                                    | What it's for                                                 |
| ----------------------------------------------------------------------- | ------------------------------------------------------------- |
| `ft.ListView(expand=True, controls=[...])`                              | A long list, built lazily                                      |
| `ft.GridView(max_extent=…, child_aspect_ratio=…)`                       | A grid, built lazily                                           |
| `key=` on a component or control                                        | Which item a row is for                                        |
| `dataclasses.replace(obj, field=value)`                                 | A copy of a frozen dataclass with one field changed            |
| `set_x(lambda current: ...)`                                            | An updater function: change state based on its current value   |
| `ft.SnackBar(content=…, action="Undo", on_action=…)` + `page.show_dialog` | A short message with an Undo button                          |
| `ft.Text(spans=[ft.TextSpan(text, style=…)])`                            | Text with differently styled parts                             |
| `ft.use_memo(fn, deps)`                                                 | Keep a computed value until its inputs change                  |
| `ft.ScrollKey("M")`, `await ref.current.scroll_to(scroll_key=…)`         | Jump to a control in a scrolling `Column`                      |
| `ft.Dismissible(...)`, `e.direction`, `confirm_dismiss(bool)`           | Swipe a row away, or refuse                                    |
| `ft.ReorderableListView(on_reorder=…)`, `ft.ReorderableDragHandle`       | Drag rows into a new order                                     |
| `on_scroll=…`, `scroll_interval=…`, `e.pixels`, `e.max_scroll_extent`   | Notice when the user nears the end                             |
| `ft.IconButton(icon, url="tel:…")`                                       | A button that opens a link: call, message or email             |

---

## 2. The examples

Run each from this module's folder with the venv active, e.g. `flet run examples/01_lists_from_data.py`. Swiping and dragging work with a mouse: click and drag.

| #   | File                                                                   | Topic                                                                   |
| --- | ---------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| —   | [`examples/contacts.py`](examples/contacts.py)                         | 40 sample contacts and an avatar helper (`python examples/contacts.py` checks them) |
| 01  | [`examples/01_lists_from_data.py`](examples/01_lists_from_data.py)     | Rows from data, `ListView` vs `Column`, 5,000 rows, the empty state      |
| 02  | [`examples/02_keys_in_lists.py`](examples/02_keys_in_lists.py)         | No key, `key=index` and `key=id`, side by side                           |
| 03  | [`examples/03_add_edit_delete.py`](examples/03_add_edit_delete.py)     | Add, inline edit, delete, Undo, updater functions                        |
| 04  | [`examples/04_search_sort_group.py`](examples/04_search_sort_group.py) | Accent-insensitive search, highlights, sort, A–Z sections, jump index    |
| 05  | [`examples/05_swipe_and_reorder.py`](examples/05_swipe_and_reorder.py) | `Dismissible` (archive, delete, refuse) and `ReorderableListView`        |
| 06  | [`examples/06_grid_and_paging.py`](examples/06_grid_and_paging.py)     | `GridView`, infinite scroll, a guard, loading and end states             |
| 07  | [`examples/07_contact_manager.py`](examples/07_contact_manager.py)     | **Contact manager**: everything together, with routes                    |

---

### Example 01: From data to rows

A contact list drawn from `SAMPLE` with one comprehension. The app bar shows how long the last change took.

- Drag the slider to 0. Read the empty state, then press its button.
- Turn on **5,000 rows**, and read the time. Switch **ListView (lazy)** off and on again. The time hardly changes: it's measured in Python, and Python builds every row either way (1.2).
- Find the one line that turns data into rows.

---

### Example 02: Keys: which row is which?

Six party invites, each row with its own checkbox and details panel (`use_state` inside the row).

- In **No key** mode, tick Ada, open Ben's details, and press **Remove first**. Ben now has the tick, and Chloé's details are open.
- Try **key=index**: exactly the same. Then **key=id**: the tick and the open panel follow their people. Try **Add at top** and **Shuffle** too.

---

### Example 03: Add, edit, delete (and Undo)

- Add "Sam Rivera" with the box at the top. Notice the new row's italic "No phone yet".
- Edit a row with the pencil: it becomes a small form, and Enter saves. The draft lives in the edit row's own state, which is why rows are keyed.
- Delete someone, then add a new person, **then** press Undo. Both are there, because Undo uses an updater function.
- Delete everyone, and read the empty state.
- `python examples/03_add_edit_delete.py --test` checks the four list helpers.

---

### Example 04: Search, sort, group

- Type `chloe` and `mun`. Both find accented names, and the matching letters are highlighted. Try `0103` (a phone number) and `work chl` (a group plus a name).
- Switch to **Last name**: new sections, new index letters.
- Tap a letter on the right to jump to its section.
- Type nonsense to see the "no results" state.
- `--test` checks `fold`, `matches`, `match_ranges` and grouping.

---

### Example 05: Swipe and reorder

- **Swipe** mode: drag a row right to archive (**Restore** appears in the app bar), and left to delete. Try deleting **Chloé** (starred): the row springs back, with a message. Undo works for both.
- **Reorder** mode: drag a row by its handle. The speed-dial numbers follow.
- `--test` checks `move()`.

---

### Example 06: Grids and loading more

A directory of 400 people, arriving 30 at a time from a pretend server.

- Scroll down. "Loading more…" appears, and the count goes up 30 at a time, never 60 or 90: that's the guard.
- Switch between grid and list (top right). Make the window wider and watch the grid add columns.
- Keep going until "That's everyone".

---

### Example 07: Contact manager (practical application)

A phone-style address book, with Module 09's router:

```text
  /                      contacts: search, favourites, A–Z with jump index, swipe to delete
  ├── /contacts/new      new contact   (modal)
  └── /contacts/:id      a contact: call, message, email, star, delete
      └── edit           edit it       (modal)
```

- Star and unstar someone on their page, then go back: the Favourites strip and the list have already changed. One `Store`, many screens.
- Add a contact with no name, then with a bad phone number: the form says what's wrong. Save, and the new contact is in the list, in the right section.
- Swipe a contact left, then Undo. Delete one from their page, then Undo.
- Search `inès` and `ines`.
- In a browser, try `/contacts/3/edit`, `/contacts/999` and `/whatever`.
- `--test` checks search, grouping, form validation and the Store's delete and Undo.

---

## 3. Common mistakes

| Symptom                                                                      | Cause                                                                    | Fix                                                                         |
| ---------------------------------------------------------------------------- | ------------------------------------------------------------------------ | --------------------------------------------------------------------------- |
| A list doesn't scroll, or nothing shows                                      | `ListView` has no height                                                 | `expand=True`, or a fixed `height`                                          |
| A tick, open panel or draft moves to the wrong row after a delete or sort    | No key, or `key=index`                                                   | `key=item.id`                                                               |
| Deleting from a list does nothing on screen                                  | The list was changed in place (`items.remove(x)`), so the setter sees "no change" | Build a new tuple                                                    |
| `FrozenInstanceError` when editing                                           | The dataclass is frozen                                                  | `dataclasses.replace(item, field=value)`                                    |
| Undo brings back the item but loses a later change                           | Undo used the list it captured earlier                                   | An updater: `set_items(lambda current: ...)`                                |
| Undo pressed twice adds the item twice                                       | No check                                                                 | Only insert if it isn't there                                               |
| "chloe" doesn't find "Chloé"                                                 | Compared raw strings                                                     | `fold()` both sides                                                         |
| Groups appear twice ("A, B, A")                                              | `groupby` on an unsorted list                                            | Sort first, by the same key                                                 |
| `scroll_to(scroll_key=...)` does nothing                                     | The list is a `ListView` or `GridView`                                   | Use a `Column(scroll=...)`, or `scroll_to(offset=...)`                      |
| A swiped row disappears but the count is wrong; it never comes back          | `on_dismiss` didn't remove the item from the data                        | Remove it in `on_dismiss`                                                   |
| After a swipe, the **next** row vanishes too (but is still in the data)       | The `Dismissible` has no key, so the "dismissed" state stays at that position | `key=item.id` on the `Dismissible`                                      |
| A swiped row stays stuck off screen, showing its background                  | `on_confirm_dismiss` never answered                                      | Always `await e.control.confirm_dismiss(True)` or `(False)`                 |
| A dragged row lands one place off                                            | Subtracted 1 from `new_index` (Flutter's raw rule)                       | Flet has already adjusted it: `insert(new, pop(old))`                       |
| Drag handles cover the trailing icon                                         | Default handles are drawn on top                                         | `show_default_drag_handles=False` + `ReorderableDragHandle`                 |
| Infinite scroll loads the same page several times                            | No guard, or the guard is state                                          | A `use_ref` guard; count pages in a ref                                     |
| Infinite scroll never loads page 2                                           | The first page doesn't fill the screen                                   | Load more at first, or offer a button                                       |

---

## 4. Exercise: Reading list

**Goal:** a small library of books, and a queue of what to read next.

```text
  Library                                    Up next
  ┌──────────────────────────────┐           ┌──────────────────────────────┐
  │ Reading list                 │           │ Reading list                 │
  │ [✓ Library ][ Up next (2)  ] │           │ [ Library  ][✓ Up next (2) ] │
  │ [🔍 Search title or author ] │           │ ⠿ 1. Dune                  ⊖ │
  │ [✓ Title][ Author ][ Year  ] │  ───────▶ │      Frank Herbert           │
  │ B                            │           │ ⠿ 2. Jane Eyre             ⊖ │
  │ 📖 Beloved                ≡+ │           │      Charlotte Brontë        │
  │    Toni Morrison · 1987      │           │  (drag ⠿ to reorder)         │
  │ D                            │           └──────────────────────────────┘
  │ 📖 Dune                   ≡✓ │
  │  (swipe left to delete)      │
  └──────────────────────────────┘
```

Start from [`exercise/reading_list.py`](exercise/reading_list.py). It **runs as it is**, with red TODO labels.

### Part A: List helpers, without a screen

| TODO | What                                                                                        |
| ---- | ------------------------------------------------------------------------------------------- |
| A1   | `fold(text)`: lower case, accents removed                                                   |
| A2   | `title_key(title)`: how a title sorts: folded, without a leading "the", "a" or "an"         |
| A3   | `matches(book, query)`: every word of the query is in the title or author                   |
| A4   | `sort_books(books, by)`: a new list sorted by title, author (surname) or year               |
| A5   | `section_of(book, by)`: the header a book goes under: "H", "B" or "1840s"                  |
| A6   | `group_books(books, by)`: sorted, then split into `(header, [books])` sections              |
| A7   | `move(items, old, new)`: a new tuple with one item moved                                    |

```bash
python exercise/reading_list.py --test
```

All 10 checks must **PASS** before Part B.

### Part B: The app

```bash
flet run exercise/reading_list.py
```

| TODO | What                                                                         | Skills                                                    |
| ---- | ---------------------------------------------------------------------------- | --------------------------------------------------------- |
| B1   | `BookRow`: one book, with a queue button                                     | Rows from data (Example 01)                               |
| B2   | `delete_book`: delete from the library **and** the queue, with Undo          | New tuples, saved indexes, updater functions (Example 03) |
| B3   | `LibraryTab`: search, sort, sections, swipe to delete, empty states          | Examples 04 and 05, keys                                  |
| B4   | `UpNextTab`: the queue, drag to reorder, unqueue                             | `ReorderableListView`, `move()` (Example 05)              |
| B5   | `tab_bar`: switch tabs, with the queue's length in the label                 | `SegmentedButton` (Module 07)                             |

Do B2 before you try swiping in B3. The books, `surname()`, `header()`, `empty_state()` and `App` are provided. All the state lives in `App`, so it survives switching tabs. Read `App` first.

### What to submit

1. `reading_list.py`
2. The output of `python exercise/reading_list.py --test` (10/10)
3. Three screenshots: the library sorted by year; a search showing the "nothing matches" state; Up next after you've dragged a book to a new place
4. Short answers:
   - **a.** Queue *Dune*, then delete it from the library, then Undo. Where is it in the library and in Up next? Which lines of your code made that happen?
   - **b.** Remove `key=b.id` from the `Dismissible` in B3 and run it. What happens, and why does a `Dismissible` insist on a key?
   - **c.** Why does `title_key("Anna Karenina")` need care, and how did you avoid the bug?

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] Search ignores case and accents (`miserables`, `BRONTE`) and needs every word
- [ ] Title, Author and Year each sort correctly, with section headers ("The Hobbit" under H, decades for Year)
- [ ] Swiping left deletes; Undo restores the book to its place, in the library and the queue
- [ ] Undo twice doesn't duplicate anything
- [ ] Both empty states appear when they should, and "Clear search" works
- [ ] + / ✓ queues and unqueues; the tab label's count follows
- [ ] Up next reorders by dragging the handle, and the numbers follow
- [ ] Every row in a changing list has a key
- [ ] Written answers

**Stretch (optional):**
- **Highlight matches** in titles and authors, as Example 04 does.
- **Jump index:** a letter column on the right of the library, like Example 07.
- **Mark as read:** swipe right to move a book to a "Finished" list, with its own Undo.

---

## 5. Review questions

1. Why is "change the data, let the component redraw" better than adding and removing controls yourself?
2. `ListView` builds rows lazily. What work does that save, and what work does it **not** save?
3. Name the three kinds of empty state, and what each should offer.
4. A checkbox tick moves to the next person after a delete. Explain why, and fix it. Why doesn't `key=i` (the position) fix it?
5. Write the new-tuple expressions for: delete by id, edit one field by id, and put an item back at index `i`.
6. What is an updater function? Describe a situation where `set_items(items + ...)` gives the wrong answer and an updater doesn't.
7. Why fold text before searching? What does `unicodedata.normalize("NFKD", ...)` do to "é"?
8. Why must you sort before `itertools.groupby`?
9. A `Dismissible` row is swiped away. What must `on_dismiss` do, and what happens if it doesn't?
10. Infinite scroll fetched page 2 three times. What was missing, and why must it be a ref rather than state?

---

## 6. Key terms

| Term                  | Meaning                                                                                  |
| --------------------- | ---------------------------------------------------------------------------------------- |
| **Lazy list**         | A list that builds only the rows scrolled into view (`ListView`, `GridView`)            |
| **Empty state**       | What a list shows when it has nothing to show, with a way forward                        |
| **Key**               | A value that says which item a row is for, so its state stays with that item            |
| **Immutable update**  | Changing data by making a new value, never by changing the old one                       |
| **Frozen dataclass**  | A dataclass whose fields can't be changed after it's made                                |
| **Updater function**  | A function passed to a state setter, called with the current value                       |
| **Undo**              | Reversing an action just taken, instead of asking first                                  |
| **Derived data**      | Data computed from state (filtered, sorted, grouped) and not stored itself              |
| **Folding**           | Making text comparable: lower case, accents removed                                      |
| **Memoization**       | Keeping a computed result until its inputs change (`use_memo`)                           |
| **Scroll key**        | A key that `scroll_to` can find and scroll to                                            |
| **Swipe to dismiss**  | Removing a row by dragging it sideways off the screen                                    |
| **Infinite scroll**   | Loading the next page automatically as the user nears the end                            |
| **Pagination**        | Fetching a long list one page (offset + size) at a time                                 |

---

## 7. Completion checklist

- [ ] Timed 5,000 rows in Example 01, in a `ListView` and a `Column`
- [ ] Saw a tick move to the wrong person in Example 02, and fixed it with `key=id`
- [ ] Deleted, added, then pressed Undo in Example 03
- [ ] Searched `chloe` and jumped to a letter in Example 04
- [ ] Tried to delete a starred contact in Example 05
- [ ] Scrolled to "That's everyone" in Example 06
- [ ] Added, starred, edited and deleted a contact in Example 07
- [ ] Exercise submitted

**Next:** [Module 11: Dialogs and notifications](../T11-Dialogs-and-Notifications/). The SnackBar here was a first taste; next come dialogs, bottom sheets, banners and notifications, and when to use each.

## References

- [Flet: Large lists](https://docs.flet.dev/cookbook/large-lists/)
- [Flet: `ListView`](https://docs.flet.dev/controls/listview/)
- [Flet: `GridView`](https://docs.flet.dev/controls/gridview/)
- [Flet: `ListTile`](https://docs.flet.dev/controls/listtile/)
- [Flet: `Column` (`scroll_to`)](https://docs.flet.dev/controls/column/)
- [Flet: `ScrollKey`](https://docs.flet.dev/types/scrollkey/)
- [Flet: `OnScrollEvent`](https://docs.flet.dev/types/onscrollevent/)
- [Flet: `Dismissible`](https://docs.flet.dev/controls/dismissible/)
- [Flet: `ReorderableListView`](https://docs.flet.dev/controls/reorderablelistview/)
- [Flet: `ReorderableDragHandle`](https://docs.flet.dev/controls/reorderabledraghandle/)
- [Flet: `SnackBar`](https://docs.flet.dev/controls/snackbar/)
- [Flet: `TextSpan`](https://docs.flet.dev/types/textspan/)
- [Material Design 3: Lists](https://m3.material.io/components/lists/overview)
- [Material Design 3: Snackbar](https://m3.material.io/components/snackbar/overview)
- [React: Rendering lists (why keys matter)](https://react.dev/learn/rendering-lists)
- [Python: `dataclasses` (`replace`, `frozen`)](https://docs.python.org/3/library/dataclasses.html)
- [Python: `itertools.groupby`](https://docs.python.org/3/library/itertools.html#itertools.groupby)
- [Python: `unicodedata`](https://docs.python.org/3/library/unicodedata.html)
