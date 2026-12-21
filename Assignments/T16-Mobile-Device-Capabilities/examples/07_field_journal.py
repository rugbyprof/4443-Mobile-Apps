"""
Example 07 - Field Journal (the module's practical application)
===============================================================
Notes from out in the world: each entry has a photo, a note, and where
and when you were. Everything from this module in one app:

  * CAMERA (Example 03): the New entry screen opens the camera where
    there is one, and offers "Choose a photo" where there isn't, or when
    the camera is refused.
  * LOCATION (Examples 02 and 06): the screen stamps the entry with a
    fix, through the device layer. It asks for permission only when you
    press Continue, saves the entry WITHOUT a location if the answer is
    no, and shows how accurate the stamp is.
  * DISTANCES: while the list is open, the app follows your position and
    shows how far away each entry is (distance_m, the haversine formula).
  * SQLITE (Module 14): journal_store.py keeps entries in journal.db and
    photos as files in photos/. Delete has Undo.
  * SHARING (Example 05): an entry's photo and text go to the system
    share sheet as BYTES (ShareFile.from_bytes). A path wouldn't work
    while you develop: Python is on your computer, the share sheet on
    the phone.
  * HAPTICS: a light tap when an entry is saved (phones only).

Location comes from the COMPOSITION ROOT in main() (Example 06):
    a phone -> DeviceLocation       anything else -> SimulatedLocation
Override with an environment variable:
    JOURNAL_LOCATION=device flet run examples/07_field_journal.py
    JOURNAL_LOCATION=simulator flet run --android examples/07_field_journal.py
With the simulator, the flask icon in the app bar opens its panel:
walk away from your entries and watch the distances change.

Run it:
    flet run --android examples/07_field_journal.py      the real thing
    flet run --web examples/07_field_journal.py          webcam + simulator
    flet run examples/07_field_journal.py                desktop: photos from files + simulator
"""

import os
from datetime import datetime

import flet as ft
import flet_camera as fc

from device import (Access, DeviceLocation, Fix, LocationError, SimulatedLocation, accuracy_words, data_dir,
                    distance_m, format_accuracy, format_coords, maps_url, support)
from device_ui import SimulatorPanel, access_card, use_simulator
from journal_store import Entry, JournalError, JournalStore

STORE = JournalStore(data_dir())


def ago(when: datetime) -> str:
    seconds = (datetime.now() - when).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60:.0f} min ago"
    if seconds < 86400:
        return f"{seconds // 3600:.0f} h ago"
    days = seconds // 86400
    return "yesterday" if days == 1 else f"{days:.0f} days ago" if days < 7 else when.strftime("%d %b %Y")


def away_text(here: Fix | None, entry: Entry) -> str:
    if here is None or not entry.has_location:
        return ""
    m = distance_m(here.lat, here.lon, entry.lat, entry.lon)
    if m < max(here.accuracy, entry.accuracy or 0, 10):     # closer than the fixes can tell apart
        return "here"
    return f"{m:.0f} m away" if m < 1000 else f"{m / 1000:.1f} km away"


def thumbnail(entry: Entry, size: int = 56) -> ft.Control:
    data = STORE.photo_bytes(entry)
    if data:
        return ft.Image(src=data, width=size, height=size, fit=ft.BoxFit.COVER, border_radius=8)
    return ft.Container(width=size, height=size, border_radius=8, bgcolor=ft.Colors.SECONDARY_CONTAINER,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.NOTES, color=ft.Colors.ON_SECONDARY_CONTAINER))


# --------------------------------------------------------------------------
# New entry
# --------------------------------------------------------------------------


@ft.component
def CameraBox(on_photo, on_no_camera):
    """Live preview and a shutter. Calls on_no_camera() if the camera won't start."""
    camera = ft.use_ref(lambda: ft.Ref()).current
    ready, set_ready = ft.use_state(False)
    taking, set_taking = ft.use_state(False)

    async def start():
        try:
            found = await camera.current.get_available_cameras()
            if not found:
                on_no_camera("No camera found.")
                return
            back = next((c for c in found if c.lens_direction == fc.CameraLensDirection.BACK), found[0])
            await camera.current.initialize(back, fc.ResolutionPreset.MEDIUM, enable_audio=False)
            set_ready(True)
        except Exception as ex:                               # refused, busy, ...
            on_no_camera(f"The camera didn't start ({type(ex).__name__}).")

    ft.use_effect(start, [])

    async def shoot(e):
        set_taking(True)
        try:
            on_photo(bytes(await camera.current.take_picture()))
        except Exception as ex:
            on_no_camera(f"Couldn't take the photo ({type(ex).__name__}).")
        finally:
            set_taking(False)

    return ft.Container(
        height=260, border_radius=12, clip_behavior=ft.ClipBehavior.HARD_EDGE, bgcolor=ft.Colors.BLACK,
        content=fc.Camera(
            ref=camera, expand=True,
            content=ft.Container(
                alignment=ft.Alignment.BOTTOM_CENTER, padding=12,
                content=ft.FloatingActionButton(
                    content=ft.ProgressRing(width=20, height=20, stroke_width=2) if taking or not ready
                    else ft.Icon(ft.Icons.CAMERA_ALT),
                    tooltip="Take photo", on_click=shoot, disabled=taking or not ready,
                ),
            ),
        ),
    )


@ft.component
def NewEntry(location, camera_ok: bool, on_saved, on_cancel, on_access_changed):
    page = ft.context.page
    use_simulator(location)
    picker = ft.use_ref(lambda: ft.FilePicker()).current
    haptics = ft.use_ref(lambda: ft.HapticFeedback()).current

    note, set_note = ft.use_state("")
    photo, set_photo = ft.use_state(None)                 # JPEG bytes
    use_camera, set_use_camera = ft.use_state(camera_ok)
    camera_note, set_camera_note = ft.use_state("")
    access, set_access = ft.use_state(None)
    fix, set_fix = ft.use_state(None)
    locating, set_locating = ft.use_state(False)
    location_error, set_location_error = ft.use_state("")
    error, set_error = ft.use_state("")
    saving, set_saving = ft.use_state(False)

    async def stamp(ask: bool):
        """Get a fix for the entry. Ask for permission only if `ask` (a button was pressed)."""
        set_locating(True)
        set_location_error("")
        try:
            now = await location.access()
            if now is Access.ASK and ask:
                now = await location.request()
                on_access_changed(now)
            set_access(now)
            if now is Access.ALLOWED:
                set_fix(await location.fix())
        except LocationError as ex:
            set_location_error(ex.message)
        finally:
            set_locating(False)

    async def on_open():
        await stamp(ask=False)                            # stamp straight away if already allowed

    ft.use_effect(on_open, [])

    async def pick(e=None):
        files = await picker.pick_files(dialog_title="Choose a photo", file_type=ft.FilePickerFileType.IMAGE,
                                        with_data=True)
        if files:
            data = files[0].bytes
            if data is None and files[0].path:
                with open(files[0].path, "rb") as f:
                    data = f.read()
            if data:
                set_photo(bytes(data))
                set_error("")

    def no_camera(why: str):
        set_use_camera(False)
        set_camera_note(why)

    async def save(e):
        set_saving(True)
        try:
            entry = STORE.add(note, fix, photo)
        except JournalError as ex:
            set_error(str(ex))
            set_saving(False)
            return
        await haptics.light_impact()
        on_saved(entry)

    if photo:
        photo_area = ft.Column(tight=True, spacing=6, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Image(src=photo, height=240, fit=ft.BoxFit.COVER, border_radius=12),
            ft.Row(controls=[
                ft.TextButton("Retake" if use_camera else "Choose another", icon=ft.Icons.REFRESH,
                              on_click=lambda e: set_photo(None) if use_camera else pick()),
                ft.TextButton("Remove photo", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda e: set_photo(None)),
            ]),
        ])
    elif use_camera:
        photo_area = ft.Column(tight=True, spacing=4, controls=[
            CameraBox(on_photo=set_photo, on_no_camera=no_camera),
            ft.TextButton("Choose a photo instead", icon=ft.Icons.PHOTO_LIBRARY_OUTLINED, on_click=pick),
        ])
    else:
        photo_area = ft.Container(
            padding=16, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=ft.Column(tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, size=36, color=ft.Colors.PRIMARY),
                ft.Text(camera_note or "No camera here.", color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER),
                ft.FilledTonalButton("Choose a photo", icon=ft.Icons.PHOTO_LIBRARY, on_click=pick),
                ft.TextButton("Try the camera again", visible=camera_ok, on_click=lambda e: set_use_camera(True)),
            ]),
        )

    if fix:
        where = ft.Row([
            ft.Icon(ft.Icons.LOCATION_ON, color=ft.Colors.PRIMARY),
            ft.Column(tight=True, spacing=0, expand=True, controls=[
                ft.Text(format_coords(fix.lat, fix.lon)),
                ft.Text(f"{format_accuracy(fix.accuracy)} · {accuracy_words(fix.accuracy)}", size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT),
            ]),
            ft.IconButton(ft.Icons.REFRESH, tooltip="Stamp again", on_click=lambda e: stamp(ask=True)),
        ])
    elif locating:
        where = ft.Row([ft.ProgressRing(width=18, height=18, stroke_width=2), ft.Text("Finding where you are...")])
    elif access is Access.ALLOWED:
        where = ft.Row([ft.Icon(ft.Icons.LOCATION_OFF, color=ft.Colors.ERROR),
                        ft.Text(location_error or "No location.", expand=True),
                        ft.TextButton("Try again", on_click=lambda e: stamp(ask=True))])
    else:
        where = access_card(access, locating, on_ask=lambda e: stamp(ask=True),
                            on_settings=lambda e: location.open_settings(), can_open_settings=not page.web,
                            why="to stamp each entry with where you were. It's optional")

    return ft.View(
        route="/new",
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.CLOSE, tooltip="Cancel", on_click=lambda e: on_cancel()),
            title=ft.Text("New entry"), center_title=False,
            actions=[ft.TextButton("Save", on_click=save, disabled=saving or not (photo or note.strip()))],
        ),
        scroll=ft.ScrollMode.AUTO, padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            photo_area,
            ft.TextField(label="Note", multiline=True, min_lines=2, max_lines=6, value=note,
                         on_change=lambda e: (set_note(e.control.value), set_error("")),
                         error=error or None),
            ft.Text("Location", weight=ft.FontWeight.BOLD),
            where,
            ft.Text("No location will be saved with this entry.", size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                    visible=fix is None and not locating and access is not None and access is not Access.ASK),
        ],
    )


# --------------------------------------------------------------------------
# One entry
# --------------------------------------------------------------------------


@ft.component
def EntryDetail(entry: Entry, here: Fix | None, on_back, on_delete):
    share = ft.use_ref(lambda: ft.Share()).current
    note, set_note = ft.use_state("")

    def text_for_sharing() -> str:
        lines = [entry.note] if entry.note else []
        lines.append(entry.created_at.strftime("%A %d %B %Y, %H:%M"))
        if entry.has_location:
            lines.append(maps_url(entry.lat, entry.lon))
        return "\n".join(lines)

    async def share_entry(e):
        data = STORE.photo_bytes(entry)
        try:
            if data:
                result = await share.share_files([ft.ShareFile.from_bytes(data, mime_type="image/jpeg",
                                                                          name=f"entry-{entry.id}.jpg")],
                                                 text=text_for_sharing())
            else:
                result = await share.share_text(text_for_sharing())
            set_note(f"Share: {result.status.name.lower()}")
        except Exception as ex:
            set_note(f"Couldn't share here ({type(ex).__name__}).")

    data = STORE.photo_bytes(entry)
    location_rows = [ft.Text("No location saved.", color=ft.Colors.ON_SURFACE_VARIANT)]
    if entry.has_location:
        location_rows = [
            ft.Row([ft.Icon(ft.Icons.LOCATION_ON, color=ft.Colors.PRIMARY),
                    ft.Text(format_coords(entry.lat, entry.lon), selectable=True)]),
            ft.Text(f"{format_accuracy(entry.accuracy or 0)} · {accuracy_words(entry.accuracy or 0)}"
                    + (f" · {away_text(here, entry)}" if away_text(here, entry) else ""),
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.OutlinedButton("Open in a map", icon=ft.Icons.MAP_OUTLINED, url=maps_url(entry.lat, entry.lon)),
        ]

    return ft.View(
        route=f"/entry/{entry.id}",
        appbar=ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back", on_click=lambda e: on_back()),
            title=ft.Text(entry.created_at.strftime("%a %d %b, %H:%M")), center_title=False,
            actions=[
                ft.IconButton(ft.Icons.SHARE, tooltip="Share", on_click=share_entry),
                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete", on_click=lambda e: on_delete(entry)),
            ],
        ),
        scroll=ft.ScrollMode.AUTO, padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Image(src=data, fit=ft.BoxFit.CONTAIN, border_radius=12, height=300) if data else ft.Container(),
            ft.Text(entry.note or "(no note)", size=18, selectable=True,
                    color=None if entry.note else ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(ago(entry.created_at), color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Divider(),
            *location_rows,
            ft.Text(note, size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=bool(note)),
        ],
    )


# --------------------------------------------------------------------------
# The list
# --------------------------------------------------------------------------


def entry_tile(entry: Entry, here: Fix | None, on_open) -> ft.Control:
    away = away_text(here, entry)
    return ft.ListTile(
        key=str(entry.id),
        leading=thumbnail(entry),
        title=ft.Text(entry.note or "Photo", max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
        subtitle=ft.Text(ago(entry.created_at) + (f" · {away}" if away else "")
                         + ("" if entry.has_location else " · no location")),
        on_click=lambda e: on_open(entry.id),
    )


def here_card(access: Access | None, here: Fix | None, sim: bool) -> ft.Control:
    if access is Access.ALLOWED and here:
        text = f"You are here {format_accuracy(here.accuracy)}" + (" (simulated)" if sim else "")
        icon = ft.Icons.MY_LOCATION
    elif access is Access.ALLOWED:
        text, icon = "Finding where you are...", ft.Icons.LOCATION_SEARCHING
    else:
        text, icon = "Distances appear once location is allowed (New entry asks).", ft.Icons.LOCATION_DISABLED
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        content=ft.Row([ft.Icon(icon, size=18, color=ft.Colors.PRIMARY),
                        ft.Text(text, size=12, color=ft.Colors.ON_SURFACE_VARIANT, expand=True)]),
    )


@ft.component
def App(location):
    page = ft.context.page
    s = support(page)
    screen, set_screen = ft.use_state(("list", None))
    _version, set_version = ft.use_state(0)
    access, set_access = ft.use_state(None)
    here, set_here = ft.use_state(None)
    sim_open, set_sim_open = ft.use_state(False)

    def refresh():
        set_version(lambda v: v + 1)

    sim_version = use_simulator(location)                 # simulator knobs changed -> check access again

    async def check_access():
        set_access(await location.access())

    ft.use_effect(check_access, [sim_version])

    # Follow the user while location is allowed: keeps "120 m away" up to date
    async def follow():
        if access is Access.ALLOWED:
            location.watch(set_here)
            try:
                set_here(await location.fix())
            except LocationError:
                pass
        return None

    ft.use_effect(follow, [access])
    ft.use_effect(lambda: (lambda: location.watch(None)), [])   # stop following when the app closes

    def saved(entry: Entry):
        set_screen(("list", None))
        refresh()
        page.show_dialog(ft.SnackBar(ft.Text("Saved" + ("" if entry.has_location else " (no location)"))))

    def delete(entry: Entry):
        gone = STORE.delete(entry.id)
        set_screen(("list", None))
        refresh()

        def undo(e):
            STORE.restore(gone)
            refresh()

        page.show_dialog(ft.SnackBar(ft.Text("Entry deleted"), action="Undo", on_action=undo, duration=5000))

    def add_samples(e):
        STORE.add_samples(around=(here.lat, here.lon) if here else (location.lat, location.lon)
                          if location.simulated else (33.8742, -98.5214))
        refresh()

    ft.use_dialog(ft.BottomSheet(
        show_drag_handle=True, scrollable=True,
        content=ft.Container(padding=ft.Padding.only(left=12, right=12, bottom=16), content=SimulatorPanel(location)),
        on_dismiss=lambda e: set_sim_open(False),
    ) if sim_open and location.simulated else None)

    kind, entry_id = screen
    if kind == "new":
        return NewEntry(location, camera_ok=s.camera, on_saved=saved,
                        on_cancel=lambda: set_screen(("list", None)), on_access_changed=set_access)
    if kind == "entry":
        entry = STORE.get(entry_id)
        if entry is not None:
            return EntryDetail(entry, here, on_back=lambda: set_screen(("list", None)), on_delete=delete)

    entries = STORE.all()                                 # read during render (Module 14)
    body = [here_card(access, here, location.simulated)]
    if entries:
        body += [entry_tile(e, here, lambda i: set_screen(("entry", i))) for e in entries]
    else:
        body.append(ft.Container(
            padding=32, alignment=ft.Alignment.CENTER,
            content=ft.Column(tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.EXPLORE_OUTLINED, size=56, color=ft.Colors.PRIMARY),
                ft.Text("Nothing in your journal yet", size=18),
                ft.Text("Tap + to add a photo and a note, stamped with where you are.",
                        color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                ft.TextButton("Add sample entries", icon=ft.Icons.AUTO_AWESOME, on_click=add_samples),
            ]),
        ))

    return ft.View(
        route="/",
        padding=0,
        appbar=ft.AppBar(
            title=ft.Text("Field journal"), center_title=False,
            actions=[ft.IconButton(ft.Icons.SCIENCE_OUTLINED, tooltip="Simulator", visible=location.simulated,
                                   on_click=lambda e: set_sim_open(True))],
        ),
        floating_action_button=ft.FloatingActionButton(icon=ft.Icons.ADD, tooltip="New entry",
                                                       on_click=lambda e: set_screen(("new", None))),
        controls=[ft.ListView(expand=True, controls=body)],
    )


def main(page: ft.Page):
    page.title = "Field journal"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    STORE.tidy()                                          # photo files left over from deletes
    # --- the composition root: which location does the app get? ---
    choice = os.environ.get("JOURNAL_LOCATION", "auto")
    use_device = choice == "device" or (choice == "auto" and support(page).mobile)
    location = DeviceLocation() if use_device else SimulatedLocation()
    page.render_views(App, location)


if __name__ == "__main__":
    ft.run(main)
