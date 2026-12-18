"""
Example 04 - Motion Sensors: a Spirit Level and Friends
=======================================================
A phone knows how it's held and how it moves:

  Accelerometer       m/s² along x, y, z, INCLUDING gravity. Lying flat, face up,
                      a phone reads about (0, 0, 9.8): gravity is all on z. Tilt it
                      and gravity spreads onto x and y. That's the spirit level.
  UserAccelerometer   the same with gravity taken OUT: only how you push it.
  Gyroscope           how fast it's turning, in radians per second, around each axis.
  ShakeDetector       counts shakes for you (built on the accelerometer).
  Magnetometer        the Earth's magnetic field: a compass. Phones only.

    x points right, y points up the screen, z points out of the screen

Things to notice:
  * Every sensor is created only if support(page).motion (or .compass)
    says so. Creating one on a desktop raises an exception (Example 01).
  * Sensors send readings FAST: 5 to 50 a second each. Re-rendering on
    every one would flood the connection to the client. So each reading
    goes into a ref (no re-render), and a 10-per-second timer redraws the
    screen from the refs. Look at the "readings/s" vs "redraws/s" numbers.
  * Raw readings jitter. The level uses a LOW-PASS FILTER:
        smooth = smooth + k * (reading - smooth)
    Small k: steady but slow to follow. k = 1: no smoothing. Try the slider.
  * interval is a request, not a promise: phones treat it as a
    suggestion, and browsers ignore it.
  * The Pause switch sets enabled=False. Sensors cost battery: switch
    them off when the screen doesn't need them.
  * In a browser on a LAPTOP, Flet allows the sensors, but there's usually
    no hardware behind them, so no readings arrive. Use your phone.

Run it:
    flet run --android examples/04_motion_sensors.py     (or --ios)
"""

import asyncio
import math
import time

import flet as ft

from device import support

INTERVALS = {"Fast": 20, "Normal": 200, "Slow": 1000}    # milliseconds between readings (requested)
LEVEL_SIZE = 220
BUBBLE = 44
COMPASS_POINTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def tilt_degrees(x: float, y: float, z: float) -> tuple[float, float]:
    """How far the phone is tipped left/right and forward/back, in degrees.
    0, 0 when it's lying flat."""
    return math.degrees(math.atan2(x, z)), math.degrees(math.atan2(y, z))


def low_pass(old: tuple | None, new: tuple, k: float) -> tuple:
    if old is None:
        return new
    return tuple(o + k * (n - o) for o, n in zip(old, new))


def magnitude(v: tuple | None) -> float:
    return math.sqrt(sum(c * c for c in v)) if v else 0.0


def heading_degrees(x: float, y: float) -> float:
    """Compass heading from the magnetometer, for a phone lying FLAT. (Tilted, it's
    wrong: real compass apps combine it with the accelerometer.)"""
    return (math.degrees(math.atan2(-x, y)) + 360) % 360


def card(title: str, subtitle: str, *controls) -> ft.Card:
    return ft.Card(content=ft.Container(padding=14, content=ft.Column(tight=True, spacing=8, controls=[
        ft.Column(tight=True, spacing=0, controls=[
            ft.Text(title, weight=ft.FontWeight.BOLD, size=16),
            ft.Text(subtitle, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
        *controls,
    ])))


def xyz_text(v: tuple | None, unit: str) -> ft.Text:
    if v is None:
        return ft.Text("waiting for readings...", color=ft.Colors.ON_SURFACE_VARIANT)
    return ft.Text("   ".join(f"{axis} {c:+6.2f}" for axis, c in zip("xyz", v)) + f"  {unit}", font_family="monospace")


def spirit_level(tilt_x: float, tilt_y: float) -> ft.Control:
    """A round level: the bubble floats towards the side that's up."""
    room = (LEVEL_SIZE - BUBBLE) / 2
    clamp = lambda v: max(-1.0, min(1.0, v))
    # Right side down -> x reading negative -> bubble goes left (to the high side).
    # Top edge up -> y reading positive -> bubble goes up (screen y grows DOWNWARDS).
    dx = clamp(tilt_x / 30) * room                     # 30° of tilt pushes the bubble to the edge
    dy = clamp(-tilt_y / 30) * room
    level = abs(tilt_x) < 1 and abs(tilt_y) < 1
    return ft.Container(
        width=LEVEL_SIZE, height=LEVEL_SIZE, border_radius=LEVEL_SIZE / 2,
        bgcolor=ft.Colors.PRIMARY_CONTAINER if level else ft.Colors.SURFACE_CONTAINER_HIGHEST,
        border=ft.Border.all(2, ft.Colors.OUTLINE),
        content=ft.Stack(width=LEVEL_SIZE, height=LEVEL_SIZE, controls=[
            ft.Container(left=LEVEL_SIZE / 2 - 30, top=LEVEL_SIZE / 2 - 30, width=60, height=60,
                         border_radius=30, border=ft.Border.all(1, ft.Colors.OUTLINE)),
            ft.Container(left=room + dx, top=room + dy, width=BUBBLE, height=BUBBLE, border_radius=BUBBLE / 2,
                         bgcolor=ft.Colors.PRIMARY if level else ft.Colors.TERTIARY),
        ]),
    )


@ft.component
def Sensors(has_compass: bool):
    """Created only where motion sensors exist."""
    latest = ft.use_ref(lambda: {"acc": None, "smooth": None, "user": None, "gyro": None, "mag": None,
                                 "count": 0, "error": ""}).current
    k_ref = ft.use_ref(0.15)
    shakes, set_shakes = ft.use_state(0)
    frame, set_frame = ft.use_state(0)
    rates, set_rates = ft.use_state((0.0, 0.0))           # readings/s, redraws/s
    interval, set_interval = ft.use_state("Normal")
    paused, set_paused = ft.use_state(False)
    k, set_k = ft.use_state(0.15)
    max_push, set_max_push = ft.use_state(0.0)

    # --- the handlers write into `latest` and DON'T re-render ---
    def on_acc(e: ft.AccelerometerReadingEvent):
        v = (e.x, e.y, e.z)
        latest["acc"] = v
        latest["smooth"] = low_pass(latest["smooth"], v, k_ref.current)
        latest["count"] += 1

    def on_user(e: ft.UserAccelerometerReadingEvent):
        latest["user"] = (e.x, e.y, e.z)
        latest["count"] += 1

    def on_gyro(e: ft.GyroscopeReadingEvent):
        latest["gyro"] = (e.x, e.y, e.z)
        latest["count"] += 1

    def on_mag(e: ft.MagnetometerReadingEvent):
        latest["mag"] = (e.x, e.y, e.z)
        latest["count"] += 1

    def on_error(e: ft.SensorErrorEvent):
        latest["error"] = e.message

    haptics = ft.use_ref(lambda: ft.HapticFeedback()).current

    async def on_shake(e):
        set_shakes(lambda n: n + 1)
        await haptics.heavy_impact()                      # a phone buzzes; elsewhere nothing happens

    def make_sensors():
        ms = ft.Duration(milliseconds=INTERVALS["Normal"])
        made = {
            "acc": ft.Accelerometer(on_reading=on_acc, on_error=on_error, interval=ms, cancel_on_error=False),
            "user": ft.UserAccelerometer(on_reading=on_user, on_error=on_error, interval=ms, cancel_on_error=False),
            "gyro": ft.Gyroscope(on_reading=on_gyro, on_error=on_error, interval=ms, cancel_on_error=False),
            "shake": ft.ShakeDetector(on_shake=on_shake, minimum_shake_count=1),
        }
        if has_compass:
            made["mag"] = ft.Magnetometer(on_reading=on_mag, on_error=on_error, interval=ms, cancel_on_error=False)
        return made

    sensors = ft.use_ref(make_sensors).current            # created once, on the first render

    # --- redraw 10 times a second from whatever arrived ---
    async def redraw():
        last_count, last_t, frames = latest["count"], time.monotonic(), 0
        while True:
            await asyncio.sleep(0.1)
            frames += 1
            set_frame(lambda f: f + 1)
            if latest["user"]:
                push = magnitude(latest["user"])
                set_max_push(lambda m: max(m, push))
            now = time.monotonic()
            if now - last_t >= 1:
                set_rates(((latest["count"] - last_count) / (now - last_t), frames / (now - last_t)))
                last_count, last_t, frames = latest["count"], now, 0

    ft.use_effect(redraw, [])

    def change_interval(name: str):
        set_interval(name)
        for key, sensor in sensors.items():
            if key != "shake":
                sensor.interval = ft.Duration(milliseconds=INTERVALS[name])
                sensor.update()

    def pause(on: bool):
        set_paused(on)
        for key, sensor in sensors.items():
            if key != "shake":                            # ShakeDetector has no `enabled` switch
                sensor.enabled = not on
                sensor.update()

    def change_k(value: float):
        k_ref.current = value                             # the handler reads the ref, so no new handler needed
        set_k(value)

    acc, smooth = latest["acc"], latest["smooth"]
    tilt_x, tilt_y = tilt_degrees(*smooth) if smooth else (0.0, 0.0)
    controls = [
        ft.Row(wrap=True, spacing=6, controls=[
            ft.Text("Interval:"),
            *[ft.Chip(label=ft.Text(f"{n} ({ms} ms)"), selected=interval == n, show_checkmark=False,
                      on_select=lambda e, n=n: change_interval(n)) for n, ms in INTERVALS.items()],
        ]),
        ft.Row([ft.Switch(label="Pause the sensors", value=paused, on_change=lambda e: pause(e.control.value))]),
        ft.Text(f"{rates[0]:.0f} readings/s arriving · {rates[1]:.0f} redraws/s", color=ft.Colors.ON_SURFACE_VARIANT),
        ft.Text(latest["error"], color=ft.Colors.ERROR, visible=bool(latest["error"])),
        card("Spirit level", "Accelerometer, smoothed",
             ft.Row([spirit_level(tilt_x, tilt_y)], alignment=ft.MainAxisAlignment.CENTER),
             ft.Text(f"left/right {tilt_x:+.1f}°   forward/back {tilt_y:+.1f}°", text_align=ft.TextAlign.CENTER),
             ft.Text("raw:", size=12), xyz_text(acc, "m/s²"),
             ft.Text("smoothed:", size=12), xyz_text(smooth, "m/s²"),
             ft.Text(f"|a| = {magnitude(acc):.2f} m/s² (≈ 9.8 when still: that's gravity)", size=12),
             ft.Row([ft.Text("Smoothing k"),
                     ft.Slider(expand=True, min=0.02, max=1, value=k, on_change=lambda e: change_k(e.control.value)),
                     ft.Text(f"{k:.2f}", width=40)])),
        card("Pushes", "UserAccelerometer: gravity removed",
             xyz_text(latest["user"], "m/s²"),
             ft.ProgressBar(value=min(magnitude(latest["user"]) / 15, 1)),
             ft.Text(f"strongest push so far: {max_push:.1f} m/s²", size=12)),
        card("Turning", "Gyroscope",
             xyz_text(latest["gyro"], "rad/s"),
             ft.Text(f"spinning at {math.degrees(magnitude(latest['gyro'])):.0f}°/s", size=12)),
        card("Shake it", "ShakeDetector + HapticFeedback",
             ft.Text(f"{shakes} shake{'s' if shakes != 1 else ''}", size=28, weight=ft.FontWeight.BOLD)),
    ]
    if has_compass:
        mag = latest["mag"]
        heading = heading_degrees(mag[0], mag[1]) if mag else None
        controls.append(card(
            "Compass", "Magnetometer (lay the phone flat)",
            xyz_text(mag, "µT"),
            ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[
                ft.Icon(ft.Icons.NAVIGATION, size=48, color=ft.Colors.ERROR,
                        rotate=-math.radians(heading or 0)),
                ft.Text("..." if heading is None else f"{heading:.0f}° {COMPASS_POINTS[round(heading / 45) % 8]}", size=24),
            ]),
        ))
    return ft.Column(spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=controls)


@ft.component
def App():
    s = support(ft.context.page)
    body = Sensors(has_compass=s.compass) if s.motion else ft.Container(
        padding=20, border_radius=12, bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        content=ft.Column(tight=True, spacing=8, controls=[
            ft.Icon(ft.Icons.PHONE_ANDROID, size=40, color=ft.Colors.PRIMARY),
            ft.Text(f"No motion sensors in a {s.where}", weight=ft.FontWeight.BOLD, size=16),
            ft.Text("Run this example on your phone, in the Flet app:"),
            ft.Text("flet run --android examples/04_motion_sensors.py", font_family="monospace", selectable=True),
            ft.Text("(or --ios). Your Python code keeps running here; the phone sends the readings.",
                    color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
    )
    return ft.View(
        route="/",
        appbar=ft.AppBar(title=ft.Text("Motion sensors"), center_title=False),
        scroll=ft.ScrollMode.AUTO, padding=12,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[body],
    )


def main(page: ft.Page):
    page.title = "Motion sensors"
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.BROWN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render_views(App)


if __name__ == "__main__":
    ft.run(main)
