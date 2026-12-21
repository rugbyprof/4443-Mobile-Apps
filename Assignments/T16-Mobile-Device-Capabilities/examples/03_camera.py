"""
Example 03 - The Camera (and a Plan B)
======================================
flet-camera gives you a LIVE PREVIEW control and a take_picture() call
that returns the photo as JPEG bytes. It works on Android, iOS and in a
browser. On a desktop there's no camera control at all, so the app
offers Plan B: pick an image file. Plan B is also what you offer when
the user says no to the camera.

The order of things:
    1. put an fc.Camera control on the page (it's blank until step 3)
    2. cameras = await camera.get_available_cameras()
    3. await camera.initialize(cameras[0], fc.ResolutionPreset.MEDIUM, enable_audio=False)
       THIS is when the phone or browser asks for permission. Saying no
       makes initialize() raise.
    4. data = await camera.take_picture()       # bytes
    5. ft.Image(src=data)                       # show it; save_photo(data) keeps it

Things to notice:
  * The camera is set up in an effect that runs once, AFTER the first
    render, because initialize() needs the control to exist on the client.
  * enable_audio=False: we only take photos, so we don't ask for the
    microphone too. Ask for as little as you can.
  * Switching between front and back cameras: set_description(camera).
  * Zoom and flash exist on phones; a browser says "not implemented",
    so those controls only appear where they work.
  * Photos go to the data folder (Module 14): look in
    examples/.flet/storage/data/photos/. In a browser (flet run --web) the
    Python code runs on your computer, so the photo is saved THERE: the
    bytes travelled from the browser to Python.

Run it:
    flet run --web examples/03_camera.py           uses your laptop's webcam
    flet run --android examples/03_camera.py       your phone
    flet run examples/03_camera.py                 desktop: Plan B only
"""

import flet as ft
import flet_camera as fc

from device import save_photo, support

LENS_NAMES = {
    fc.CameraLensDirection.BACK: "Back",
    fc.CameraLensDirection.FRONT: "Front",
    fc.CameraLensDirection.EXTERNAL: "External",
}
FLASH_ORDER = [fc.FlashMode.OFF, fc.FlashMode.AUTO, fc.FlashMode.ALWAYS]
FLASH_ICONS = {fc.FlashMode.OFF: ft.Icons.FLASH_OFF, fc.FlashMode.AUTO: ft.Icons.FLASH_AUTO,
               fc.FlashMode.ALWAYS: ft.Icons.FLASH_ON}


def camera_label(c: fc.CameraDescription, index: int) -> str:
    return f"{LENS_NAMES.get(c.lens_direction, 'Camera')} {index + 1}" if c.lens_direction == fc.CameraLensDirection.EXTERNAL \
        else LENS_NAMES.get(c.lens_direction, c.name)


@ft.component
def CameraPanel(on_photo, on_give_up):
    """The live camera. Only ever created where support(page).camera is True."""
    camera = ft.use_ref(lambda: ft.Ref()).current         # a Ref to the Camera control, stable across renders
    cameras, set_cameras = ft.use_state([])
    chosen, set_chosen = ft.use_state(0)
    phase, set_phase = ft.use_state("starting")           # starting / ready / failed
    error, set_error = ft.use_state("")
    taking, set_taking = ft.use_state(False)
    zoom_range, set_zoom_range = ft.use_state(None)       # (min, max) or None where zoom doesn't work
    zoom, set_zoom = ft.use_state(1.0)
    flash, set_flash = ft.use_state(None)                 # None where flash doesn't work

    async def start():
        try:
            found = await camera.current.get_available_cameras()
            if not found:
                set_phase("failed")
                set_error("No camera found.")
                return
            # prefer the back camera, like a camera app does
            first = next((i for i, c in enumerate(found) if c.lens_direction == fc.CameraLensDirection.BACK), 0)
            set_cameras(found)
            set_chosen(first)
            await camera.current.initialize(found[first], fc.ResolutionPreset.MEDIUM, enable_audio=False)
            set_phase("ready")
        except Exception as ex:                           # permission refused, camera busy, ...
            set_phase("failed")
            set_error(f"{type(ex).__name__}: {ex}")
            return
        await find_extras()

    async def find_extras():
        """Zoom and flash: phones only. Ask, and hide the controls if the answer is an error."""
        try:
            low, high = await camera.current.get_min_zoom_level(), await camera.current.get_max_zoom_level()
            set_zoom_range((low, high) if high > low else None)
            set_zoom(low)
        except Exception:
            set_zoom_range(None)
        try:
            await camera.current.set_flash_mode(fc.FlashMode.OFF)
            set_flash(fc.FlashMode.OFF)
        except Exception:
            set_flash(None)

    ft.use_effect(start, [])

    async def switch(index: int):
        set_chosen(index)
        set_phase("starting")
        try:
            await camera.current.set_description(cameras[index])
            set_phase("ready")
            await find_extras()
        except Exception as ex:
            set_phase("failed")
            set_error(f"{type(ex).__name__}: {ex}")

    async def take(e):
        set_taking(True)
        try:
            data = await camera.current.take_picture()
            on_photo(bytes(data), "camera")
        except Exception as ex:
            set_error(f"take_picture: {type(ex).__name__}: {ex}")
        finally:
            set_taking(False)

    async def change_zoom(e):
        set_zoom(e.control.value)
        await camera.current.set_zoom_level(e.control.value)

    async def cycle_flash(e):
        mode = FLASH_ORDER[(FLASH_ORDER.index(flash) + 1) % len(FLASH_ORDER)]
        await camera.current.set_flash_mode(mode)
        set_flash(mode)

    overlay = None
    if phase == "starting":
        overlay = ft.Container(alignment=ft.Alignment.CENTER, content=ft.ProgressRing())
    elif phase == "failed":
        overlay = ft.Container(
            alignment=ft.Alignment.CENTER, padding=16, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=ft.Column(tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.NO_PHOTOGRAPHY, size=40, color=ft.Colors.ERROR),
                ft.Text("The camera didn't start", weight=ft.FontWeight.BOLD),
                ft.Text(error, size=12, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
                ft.FilledTonalButton("Pick a photo instead", icon=ft.Icons.PHOTO_LIBRARY, on_click=on_give_up),
            ]),
        )

    return ft.Column(spacing=8, controls=[
        ft.Container(
            height=300, border_radius=12, clip_behavior=ft.ClipBehavior.HARD_EDGE, bgcolor=ft.Colors.BLACK,
            content=fc.Camera(ref=camera, expand=True, content=overlay,
                              on_state_change=lambda e: set_error(e.error_description) if e.has_error else None),
        ),
        ft.Row(wrap=True, spacing=6, visible=len(cameras) > 1, controls=[
            ft.Chip(label=ft.Text(camera_label(c, i)), selected=i == chosen, show_checkmark=False,
                    on_select=lambda e, i=i: switch(i))
            for i, c in enumerate(cameras)
        ]),
        ft.Row(visible=zoom_range is not None, controls=[
            ft.Icon(ft.Icons.ZOOM_IN),
            ft.Slider(expand=True, value=zoom, min=zoom_range[0] if zoom_range else 1,
                      max=min(zoom_range[1], 8) if zoom_range else 2, on_change_end=change_zoom),
            ft.Text(f"{zoom:.1f}×", width=40),
        ]),
        ft.Row(alignment=ft.MainAxisAlignment.CENTER, spacing=16, controls=[
            ft.IconButton(FLASH_ICONS[flash], tooltip="Flash", on_click=cycle_flash) if flash is not None
            else ft.Container(width=40),                  # keeps the shutter in the middle
            ft.FloatingActionButton(
                content=ft.ProgressRing(width=20, height=20, stroke_width=2, color=ft.Colors.ON_PRIMARY_CONTAINER) if taking
                else ft.Icon(ft.Icons.CAMERA_ALT),
                tooltip="Take photo", on_click=take, disabled=phase != "ready" or taking,
            ),
            ft.IconButton(ft.Icons.PHOTO_LIBRARY_OUTLINED, tooltip="Pick a photo instead", on_click=on_give_up),
        ]),
    ])


@ft.component
def App():
    page = ft.context.page
    s = support(page)
    picker = ft.use_ref(lambda: ft.FilePicker()).current
    use_camera, set_use_camera = ft.use_state(s.camera)
    photos, set_photos = ft.use_state([])                 # newest first: (bytes, source, saved path)
    shown, set_shown = ft.use_state(0)
    note, set_note = ft.use_state("")

    def add_photo(data: bytes, source: str):
        path = save_photo(data)
        set_photos(lambda old: [(data, source, path)] + old)
        set_shown(0)
        set_note(f"{len(data) / 1024:.0f} KB from the {source} -> {path.parent.name}/{path.name}")

    async def pick(e=None):
        files = await picker.pick_files(dialog_title="Choose a photo", file_type=ft.FilePickerFileType.IMAGE,
                                        with_data=True)
        if not files:
            set_note("No photo chosen.")
            return
        f = files[0]
        data = f.bytes
        if data is None and f.path:                       # some platforms give a path instead of bytes
            with open(f.path, "rb") as fh:
                data = fh.read()
        if data:
            add_photo(bytes(data), "file picker")

    def give_up(e=None):
        set_use_camera(False)

    if use_camera:
        top = CameraPanel(on_photo=add_photo, on_give_up=give_up)
    else:
        top = ft.Container(
            padding=20, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
            content=ft.Column(tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.PHOTO_LIBRARY, size=40, color=ft.Colors.PRIMARY),
                ft.Text("Plan B: choose a photo", weight=ft.FontWeight.BOLD),
                ft.Text("No camera control in this client." if not s.camera else "The camera is switched off.",
                        color=ft.Colors.ON_SURFACE_VARIANT),
                ft.FilledButton("Choose a photo", icon=ft.Icons.UPLOAD_FILE, on_click=pick),
                ft.TextButton("Back to the camera", visible=s.camera, on_click=lambda e: set_use_camera(True)),
            ]),
        )

    big = None
    if photos:
        data, source, path = photos[min(shown, len(photos) - 1)]
        big = ft.Column(tight=True, controls=[
            ft.Image(src=data, height=220, fit=ft.BoxFit.CONTAIN, border_radius=8),
            ft.Text(f"From the {source} · saved as {path.name}", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ])

    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Camera"), center_title=False),
        scroll=ft.ScrollMode.AUTO,
        padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            top,
            ft.Text(note, size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=bool(note)),
            ft.Text(f"Photos ({len(photos)})", weight=ft.FontWeight.BOLD),
            ft.Row(scroll=ft.ScrollMode.AUTO, controls=[
                ft.Container(
                    content=ft.Image(src=data, width=72, height=72, fit=ft.BoxFit.COVER, border_radius=8),
                    border=ft.Border.all(3, ft.Colors.PRIMARY) if i == shown else None, border_radius=10,
                    on_click=lambda e, i=i: set_shown(i),
                )
                for i, (data, _, _) in enumerate(photos)
            ]) if photos else ft.Text("None yet.", color=ft.Colors.ON_SURFACE_VARIANT),
            big or ft.Container(),
        ],
    )


def main(page: ft.Page):
    page.title = "Camera"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
