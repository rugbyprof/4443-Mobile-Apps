"""
device.py - Shared by this module's examples
============================================
    support(page)           what THIS client can do: which device features exist here
    Fix                     one location reading, as our own small object
    Access                  the four answers that matter: ALLOWED, ASK, BLOCKED, OFF
    LocationError           why there's no location, in words you can show the user
    DeviceLocation          the real thing: flet-geolocator behind a small interface
    SimulatedLocation       a stand-in with the SAME interface, for a laptop or a test
    distance_m(...)         metres between two points (the haversine formula)
    offset(...)             the point so many metres north and east of another
    format_coords(...), format_accuracy(...), accuracy_words(...), maps_url(...)
    data_dir(), save_photo(bytes)   the app's data folder (Module 14), and a photo saved in it

Why a layer at all? (Module 15)
    The screens of Examples 06 and 07 and the exercise never import
    flet_geolocator. They're handed "a location" and call
    access(), request(), fix() and watch() on it. main() decides which one:
    DeviceLocation on a phone, SimulatedLocation on a laptop, where you
    can't walk around the block with your computer to test a "you've
    arrived" message.

Run this file to check the maths and the simulator, without a screen:
    python examples/device.py
"""

import asyncio
import math
import os
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Callable

import flet as ft

# --------------------------------------------------------------------------
# What can this client do?
# --------------------------------------------------------------------------

PLATFORM_NAMES = {
    ft.PagePlatform.ANDROID: "Android",
    ft.PagePlatform.IOS: "iOS",
    ft.PagePlatform.MACOS: "macOS",
    ft.PagePlatform.WINDOWS: "Windows",
    ft.PagePlatform.LINUX: "Linux",
}


@dataclass(frozen=True)
class Support:
    """Which device features exist in the client this page is running in.

    These follow the platform checks inside Flet 1.1 itself: creating, say,
    an ft.Accelerometer on a desktop raises FletUnsupportedPlatformException,
    so ask here FIRST and only create what's supported."""

    platform: str        # "Android", "iOS", "macOS", ...
    web: bool            # running in a browser
    mobile: bool         # Android or iOS app (the Flet app, or a built app)
    location: bool       # flet-geolocator: everywhere
    camera: bool         # flet-camera: Android, iOS, web
    motion: bool         # Accelerometer, UserAccelerometer, Gyroscope, ShakeDetector: Android, iOS, web
    compass: bool        # Magnetometer: Android, iOS only
    barometer: bool      # Barometer: Android, iOS only
    permissions: bool    # flet-permission-handler: Android, iOS, Windows, web
    notifications: bool  # flet-notifications: everywhere (web: needs a secure page, localhost counts)
    haptics: bool        # HapticFeedback: does something only on a phone (silently nothing elsewhere)

    @property
    def where(self) -> str:
        """'Android app', 'web browser on macOS', 'macOS desktop app', ..."""
        if self.web:
            return f"web browser on {self.platform}"
        return f"{self.platform} {'app' if self.mobile else 'desktop app'}"


def support(page: ft.Page) -> Support:
    platform = page.platform
    web = bool(page.web)
    mobile = platform.is_mobile() and not web
    phone_or_browser = platform.is_mobile() or web
    return Support(
        platform=PLATFORM_NAMES.get(platform, str(platform.value)),
        web=web,
        mobile=mobile,
        location=True,
        camera=phone_or_browser,
        motion=phone_or_browser,
        compass=mobile,
        barometer=mobile,
        permissions=phone_or_browser or platform == ft.PagePlatform.WINDOWS,
        notifications=True,
        haptics=mobile,
    )


# --------------------------------------------------------------------------
# Locations, our way
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Fix:
    """One location reading. Our own type, so screens don't depend on the plugin's."""

    lat: float
    lon: float
    accuracy: float              # metres: the true spot is PROBABLY within this radius
    at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    simulated: bool = False

    def age_s(self, now: datetime | None = None) -> float:
        return ((now or datetime.now(timezone.utc)) - self.at).total_seconds()


class Access(Enum):
    """What the app may do about location right now. Four cases, each with its own screen."""

    ALLOWED = "allowed"   # go ahead
    ASK = "ask"           # not decided yet (or "no" once on Android): explain, then ask
    BLOCKED = "blocked"   # "don't ask again": only the Settings app can change it
    OFF = "off"           # location is switched off for the whole device


MESSAGES = {
    Access.ASK: "Location permission hasn't been given.",
    Access.BLOCKED: "Location is blocked for this app. Turn it on in Settings.",
    Access.OFF: "Location is switched off on this device.",
    "timeout": "Couldn't get a location in time. Are you indoors?",
    "error": "Couldn't get a location.",
}


class LocationError(Exception):
    """Why there's no location. `reason` is an Access or 'timeout' / 'error'."""

    def __init__(self, reason, detail: str = ""):
        self.reason = reason
        self.detail = detail
        super().__init__(MESSAGES.get(reason, MESSAGES["error"]) + (f" ({detail})" if detail else ""))

    @property
    def message(self) -> str:
        return MESSAGES.get(self.reason, MESSAGES["error"])


Watcher = Callable[[Fix], None]


class DeviceLocation:
    """flet-geolocator behind the four methods the screens use.

    Create it where a page exists (in main, or once in a component with
    use_ref): like every Flet service, the Geolocator registers itself
    with the page when it's created."""

    name = "This device"
    simulated = False

    def __init__(self, high_accuracy: bool = True, distance_filter_m: int = 0):
        import flet_geolocator as ftg          # imported here so the maths runs without it

        self._ftg = ftg
        accuracy = ftg.GeolocatorPositionAccuracy.HIGH if high_accuracy else ftg.GeolocatorPositionAccuracy.LOW
        self._geo = ftg.Geolocator(
            configuration=ftg.GeolocatorConfiguration(accuracy=accuracy, distance_filter=distance_filter_m),
            on_error=self._failed,
        )
        self._watcher: Watcher | None = None
        self.last_error = ""                    # the plugin's last on_error message, if any

    def _to_access(self, status) -> Access:
        S = self._ftg.GeolocatorPermissionStatus
        if status in (S.WHILE_IN_USE, S.ALWAYS):
            return Access.ALLOWED
        if status == S.DENIED_FOREVER:
            return Access.BLOCKED
        return Access.ASK                               # DENIED (can ask again) or UNABLE_TO_DETERMINE

    async def access(self) -> Access:
        """Ask the device, without prompting the user."""
        if not await self._geo.is_location_service_enabled():
            return Access.OFF
        return self._to_access(await self._geo.get_permission_status())

    async def request(self) -> Access:
        """Show the system's "Allow location?" prompt (if it still may). Call it from a tap."""
        if not await self._geo.is_location_service_enabled():
            return Access.OFF
        return self._to_access(await self._geo.request_permission())

    async def fix(self, timeout: float = 20) -> Fix:
        """The current location. Raises LocationError instead of returning nonsense."""
        access = await self.access()
        if access is not Access.ALLOWED:
            raise LocationError(access)
        try:
            p = await asyncio.wait_for(self._geo.get_current_position(), timeout)
        except asyncio.TimeoutError:
            raise LocationError("timeout") from None
        except RuntimeError as ex:                       # the plugin reports refusals as RuntimeError
            raise LocationError("error", str(ex)) from None
        return Fix(p.latitude, p.longitude, p.accuracy or 0.0, p.timestamp or datetime.now(timezone.utc))

    def watch(self, on_fix: Watcher | None) -> None:
        """Call on_fix with every new position; watch(None) stops. Setting the
        handler is what starts the device's position stream."""
        self._watcher = on_fix
        self._geo.on_position_change = self._moved if on_fix else None
        self._geo.update()

    def _moved(self, e) -> None:
        p = e.position
        if self._watcher and p.latitude is not None:
            self._watcher(Fix(p.latitude, p.longitude, p.accuracy or 0.0, p.timestamp or datetime.now(timezone.utc)))

    def _failed(self, e) -> None:
        self.last_error = str(e.data)

    async def open_settings(self) -> bool:
        """Open this app's page in the Settings app (not available in a browser)."""
        try:
            return await self._geo.open_app_settings()
        except ft.FletUnsupportedPlatformException:
            return False


# A starting point for the simulator. Any point works; this one is in north Texas.
START = (33.8742, -98.5214)


class SimulatedLocation:
    """Pretends to be a phone's location, with the same methods as DeviceLocation.

    The extra knobs are what a real phone won't let you set from a laptop:
        sim.access_now = Access.ASK      what the "device" says before you ask
        sim.answer = "allow"             what the "user" taps when asked: allow / deny / block
        sim.service_on = False           location switched off
        sim.accuracy = 65                a poor fix (indoors, Wi-Fi only)
        sim.move(north_m=20)             walk 20 m north; watchers are told
        sim.fail_next = "timeout"        the next fix() fails
    `on_change` listeners are told whenever any of that changes, so a
    simulator panel can redraw."""

    name = "Simulator"
    simulated = True

    def __init__(self, lat: float = START[0], lon: float = START[1], accuracy: float = 5.0,
                 access: Access = Access.ASK, answer: str = "allow", delay: float = 0.6,
                 jitter_m: float = 1.5, seed: int | None = None):
        self.lat, self.lon = lat, lon
        self.accuracy = accuracy
        self.access_now = access
        self.answer = answer
        self.service_on = True
        self.delay = delay
        self.jitter_m = jitter_m
        self.fail_next: str | None = None
        self.asked = 0
        self._random = random.Random(seed)
        self._watcher: Watcher | None = None
        self._listeners: list[Callable[[], None]] = []

    # --- the same interface as DeviceLocation ---

    async def access(self) -> Access:
        return Access.OFF if not self.service_on else self.access_now

    async def request(self) -> Access:
        if not self.service_on:
            return Access.OFF
        await asyncio.sleep(self.delay)                # the "user" reading the prompt
        if self.access_now is Access.ASK:
            self.asked += 1
            self.access_now = {"allow": Access.ALLOWED, "block": Access.BLOCKED}.get(self.answer, Access.ASK)
            self._changed()
        return self.access_now

    async def fix(self, timeout: float = 20) -> Fix:
        access = await self.access()
        if access is not Access.ALLOWED:
            raise LocationError(access)
        await asyncio.sleep(self.delay)
        if self.fail_next:
            reason, self.fail_next = self.fail_next, None
            self._changed()
            raise LocationError(reason)
        return self._reading()

    def watch(self, on_fix: Watcher | None) -> None:
        self._watcher = on_fix

    async def open_settings(self) -> bool:
        return False

    # --- simulator controls ---

    def move(self, north_m: float = 0, east_m: float = 0) -> None:
        self.lat, self.lon = offset(self.lat, self.lon, north_m, east_m)
        self._changed()
        self._tell_watcher()

    def place(self, lat: float, lon: float) -> None:
        self.lat, self.lon = lat, lon
        self._changed()
        self._tell_watcher()

    def set(self, **settings) -> None:
        """sim.set(access_now=Access.ASK, answer="block", ...): change knobs and redraw."""
        for name, value in settings.items():
            if not hasattr(self, name):
                raise AttributeError(name)
            setattr(self, name, value)
        self._changed()
        if "accuracy" in settings:
            self._tell_watcher()

    def on_change(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Subscribe; returns a function that unsubscribes."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener) if listener in self._listeners else None

    def _reading(self) -> Fix:
        lat, lon = offset(self.lat, self.lon,
                          self._random.gauss(0, self.jitter_m), self._random.gauss(0, self.jitter_m))
        return Fix(lat, lon, self.accuracy, simulated=True)

    def _tell_watcher(self) -> None:
        if self._watcher and self.service_on and self.access_now is Access.ALLOWED:
            self._watcher(self._reading())

    def _changed(self) -> None:
        for listener in list(self._listeners):
            listener()


# --------------------------------------------------------------------------
# A little geography
# --------------------------------------------------------------------------

EARTH_RADIUS_M = 6_371_000


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance along the Earth's surface, in metres (the haversine formula).

    The Earth is treated as a sphere, so this is off by up to about 0.5%,
    which is far smaller than a phone's accuracy."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def offset(lat: float, lon: float, north_m: float = 0, east_m: float = 0) -> tuple[float, float]:
    """The point north_m metres north and east_m metres east of (lat, lon).

    One degree of latitude is always about 111 km. One degree of longitude
    shrinks towards the poles: it's 111 km times cos(latitude). Fine for
    distances of a few km."""
    dlat = math.degrees(north_m / EARTH_RADIUS_M)
    dlon = math.degrees(east_m / (EARTH_RADIUS_M * math.cos(math.radians(lat))))
    return lat + dlat, lon + dlon


def format_coords(lat: float, lon: float, places: int = 5) -> str:
    """33.87420° N, 98.52140° W. Five decimal places is about 1 m: more is just noise."""
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    return f"{abs(lat):.{places}f}° {ns}, {abs(lon):.{places}f}° {ew}"


def format_accuracy(metres: float) -> str:
    if metres <= 0:
        return "± ? m"
    if metres >= 1000:
        return f"± {metres / 1000:.1f} km"
    return f"± {metres:.0f} m"


def accuracy_words(metres: float) -> str:
    """Rough meaning of an accuracy value, for people."""
    if metres <= 0:
        return "unknown accuracy"
    if metres <= 10:
        return "good (satellite)"
    if metres <= 50:
        return "fair"
    if metres <= 500:
        return "rough (Wi-Fi or phone masts)"
    return "very rough (city-sized)"


def maps_url(lat: float, lon: float, zoom: int = 18) -> str:
    """A link that opens OpenStreetMap at this point, in any browser."""
    return f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map={zoom}/{lat:.6f}/{lon:.6f}"


# --------------------------------------------------------------------------
# Files (Module 14)
# --------------------------------------------------------------------------


def data_dir() -> Path:
    """The app's private data folder: FLET_APP_STORAGE_DATA under flet run and in
    built apps, else .flet/storage/data next to this file (plain `python`)."""
    folder = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(folder) if folder else Path(__file__).resolve().parent / ".flet" / "storage" / "data"
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_photo(data: bytes, folder: str = "photos", name: str | None = None) -> Path:
    """Save JPEG bytes in the data folder; returns the path. Written to a .tmp
    file first and swapped in, so a crash can't leave half a photo (Module 14)."""
    target_dir = data_dir() / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    name = name or datetime.now().strftime("photo-%Y%m%d-%H%M%S-%f.jpg")
    path = target_dir / name
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)
    return path


# --------------------------------------------------------------------------
# Self-test: python examples/device.py
# --------------------------------------------------------------------------


def _self_test() -> None:
    checks: list[tuple[str, bool]] = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    # one degree of latitude is ~111.2 km
    check("1 degree of latitude ≈ 111.2 km", abs(distance_m(0, 0, 1, 0) - 111_195) < 10)
    # London -> Paris, about 344 km
    check("London to Paris ≈ 344 km", 340_000 < distance_m(51.5074, -0.1278, 48.8566, 2.3522) < 348_000)
    check("same point is 0 m", distance_m(*START, *START) == 0)
    lat, lon = offset(*START, north_m=100, east_m=0)
    check("offset 100 m north is 100 m away", abs(distance_m(*START, lat, lon) - 100) < 0.01)
    lat, lon = offset(*START, north_m=0, east_m=250)
    check("offset 250 m east is 250 m away", abs(distance_m(*START, lat, lon) - 250) < 0.05)
    check("format_coords", format_coords(33.8742, -98.5214) == "33.87420° N, 98.52140° W")
    check("format_accuracy", (format_accuracy(12.4), format_accuracy(1500), format_accuracy(0)) == ("± 12 m", "± 1.5 km", "± ? m"))

    async def simulator():
        sim = SimulatedLocation(delay=0, seed=1)
        check("simulator starts at ASK", await sim.access() is Access.ASK)
        try:
            await sim.fix()
            check("fix() refuses before permission", False)
        except LocationError as ex:
            check("fix() refuses before permission", ex.reason is Access.ASK)
        check("request() + answer allow -> ALLOWED", await sim.request() is Access.ALLOWED)
        f = await sim.fix()
        check("fix is near the start", distance_m(*START, f.lat, f.lon) < 10 and f.simulated)
        seen = []
        sim.watch(seen.append)
        sim.move(north_m=50)
        check("move() tells the watcher", len(seen) == 1 and 40 < distance_m(*START, seen[0].lat, seen[0].lon) < 60)
        sim.set(service_on=False)
        check("service off -> OFF", await sim.access() is Access.OFF)
        blocked = SimulatedLocation(delay=0, answer="block")
        check("answer block -> BLOCKED", await blocked.request() is Access.BLOCKED)
        denied = SimulatedLocation(delay=0, answer="deny")
        check("answer deny -> still ASK", await denied.request() is Access.ASK)

    asyncio.run(simulator())
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    passed = sum(ok for _, ok in checks)
    print(f"\n{passed}/{len(checks)} passed")


if __name__ == "__main__":
    _self_test()
