<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T16-Mobile-Device-Capabilities
name: T16-Mobile-Device-Capabilities
title: Mobile Device Capabilities
description: Where device code runs; what exists on which platform and checking before
  creating; the Flet extensions (geolocator, camera, notifications, permission handler);
  the permission lifecycle (ask, blocked, off, Settings and back); location fixes,
  accuracy, streams and the haversine formula; camera preview, photos and a file-picker
  Plan B; motion sensors, smoothing and redraw rates; system notifications, haptics,
  share, clipboard, wakelock; a device layer with a simulator; build a field journal.
category: Assignments
date_due:
  month: 5
  day: 3
  year: 2027
  hour: 2359
```

</details>

# Module 16: Mobile Device Capabilities

<center><img src="./images/progress-16.svg" width="600"></center>

**Practical application:** GPS, camera and sensors: a field journal

> **Time:** 5 hours
> **You need:** Module 05 (`use_state`, `use_effect`, `use_ref`), Module 08 (`page.platform`), Module 11 (SnackBars, `use_dialog`), Module 13 (async handlers, effects that are cancelled), Module 14 (the data folder, SQLite) and Module 15 (layers, dependency injection, the composition root). Until now, an app could have been a web page. This module uses what makes a phone a phone: it knows **where** it is, it has a **camera**, it feels how it's **held and moved**, and it can **tap you on the shoulder** with a notification.
>
> **You also need a phone** for parts of this module: Android or iOS, with the free **Flet** app from Google Play or the App Store. A laptop can do a lot (Section 1.2), but it can't feel a shake.

---

## Learning objectives

By the end of this module you can:

1. Explain where your Python code runs and where the hardware is, during development (`flet run --android`) and in a built app.
2. Find out which device features exist in the current client, and create a sensor or a camera **only** where it's supported.
3. Install and use Flet's device extensions: `flet-geolocator`, `flet-camera`, `flet-notifications` and `flet-permission-handler`.
4. Handle the whole permission lifecycle: explain before asking, ask from a tap, cope with "no", "never" and "location off", send the user to Settings, and check again when they come back.
5. Get a location fix, read its **accuracy**, follow the user with a position stream, and work out distances with the haversine formula.
6. Show a live camera preview, take a photo, save it, and fall back to picking a file when there's no camera or the user says no.
7. Read the accelerometer, gyroscope and shake detector; smooth noisy readings; and redraw at a sensible rate instead of on every reading.
8. Send system notifications (now and scheduled), and use haptics, the share sheet, the clipboard and the wakelock.
9. Put device access behind a small interface with a **simulator**, so the app can be built and tested on a laptop.

---

## 1. Background

### 1.1 Where does the code run? Where is the hardware?

In every module so far it didn't matter much. Now it does.

```text
   flet run --android app.py

   YOUR COMPUTER                                 YOUR PHONE (the Flet app)
   ┌───────────────────────────┐   Wi-Fi         ┌──────────────────────────┐
   │ Python: your code runs    │ ◀─────────────▶ │ the client: draws the    │
   │ here, files are saved     │  "get position" │ controls, OWNS THE GPS,  │
   │ here                      │ ──────────────▶ │ camera, sensors          │
   │                           │ ◀────────────── │                          │
   │                           │  lat, lon, ±m   │                          │
   └───────────────────────────┘                 └──────────────────────────┘
```

Flet always has two halves: **your Python code**, and a **client** that draws the controls. The client can be a desktop window, a browser tab, the Flet app on your phone, or (Module 19) an app you built. The client owns the hardware. When your code asks for the battery level or a location, the question travels to the client and the answer comes back. That's why every device call is `await`ed.

| How you run it                        | Python runs on | The hardware is      | Files your code saves are on |
| ------------------------------------- | -------------- | -------------------- | ---------------------------- |
| `flet run app.py`                     | your computer  | your computer        | your computer                |
| `flet run --web app.py`               | your computer  | the browser's device | your computer                |
| `flet run --android app.py`           | your computer  | **the phone**        | **your computer**            |
| A built app (`flet build`, Module 19) | the phone      | the phone            | the phone                    |

The third row surprises people. A photo taken on the phone travels to your computer as bytes, and `save_photo()` writes it **there**. And a path on your computer means nothing to the phone, which is why Example 07 shares a photo as bytes and not as a path.

### 1.2 What exists where

Not every client has every feature. Flet checks, and **refuses to create** a control on a platform that doesn't support it:

| Feature                                 | Android, iOS | Browser                                              | Desktop (macOS, Windows, Linux) |
| --------------------------------------- | ------------ | ---------------------------------------------------- | ------------------------------- |
| Location (`flet-geolocator`)            | ✓            | ✓                                                    | ✓ (often Wi-Fi only: rough)     |
| Camera (`flet-camera`)                  | ✓            | ✓ (the webcam)                                       | ✗                               |
| Accelerometer, Gyroscope, ShakeDetector | ✓            | ✓ (if the device has them: a laptop usually doesn't) | ✗                               |
| Magnetometer (compass), Barometer       | ✓            | ✗                                                    | ✗                               |
| Notifications (`flet-notifications`)    | ✓            | ✓ (https or localhost)                               | ✓ (scheduling: not Linux)       |
| Permission handler                      | ✓            | ✓                                                    | Windows only                    |
| Battery, Connectivity, Share, Clipboard | ✓            | ✓ (mostly)                                           | ✓                               |
| HapticFeedback                          | ✓            | does nothing                                         | does nothing                    |

So on a laptop you can do most of this module with `flet run --web` (a real webcam, and a location from Wi-Fi). Motion sensors and the compass need the phone.

`support(page)` in [`examples/device.py`](examples/device.py) turns those rules into one object:

```python
s = support(page)
s.where          # 'Android app', 'web browser on macOS', 'macOS desktop app'
s.camera, s.motion, s.compass, s.haptics, ...
```

**Ask first, then create.** Every Flet service registers itself with the page the moment it's created. On a desktop, `ft.Accelerometer()` raises `FletUnsupportedPlatformException` right there, in the constructor. A camera control is worse: once an unsupported `fc.Camera` is on the page, **every later update fails**, and the app stops responding to anything. Wrapping it in `try` is too late. So:

```python
sensors = ft.use_ref(lambda: make_sensors()).current if s.motion else None
body = CameraPanel(...) if s.camera else PickAPhoto(...)
```

### 1.3 The extensions

Location, camera, notifications and the permission handler aren't in the core `flet` package. They're **extensions**: a Python package plus native code for each platform.

```bash
pip install -r requirements.txt     # flet-geolocator, flet-camera, flet-notifications, flet-permission-handler
```

```python
import flet_geolocator as ftg
import flet_camera as fc
import flet_notifications as ftn
```

The native half of these four is **already inside** the Flet desktop client, the web client and the Flet phone app, so `pip install` is all `flet run` needs. (Extensions that aren't built in only work after `flet build`, Module 19.) Keep their versions the same as `flet`'s.

Battery, Connectivity, HapticFeedback, Share, Clipboard, Wakelock, FilePicker and the motion sensors are part of core `flet`: `ft.Battery()`, `ft.Accelerometer()` and so on.

**Services, not controls.** Most of these are *services*: invisible objects that register with the page when they're created. Create each one **once** and keep it. In a component, that's `use_ref`:

```python
geo = ft.use_ref(lambda: ftg.Geolocator()).current      # created on the first render, kept after that
```

(The camera is the exception: it's a visible control, placed in the tree like any other.)

### 1.4 Permissions: four cases, each with its own screen

The operating system protects location, the camera, the microphone and notifications. The **user** decides, and the app has to live with the answer.

```text
              access()           tap "Continue"           request()
  ┌─────────┐ never prompts      ┌──────────────┐ shows the system prompt ┌──────────┐
  │  ASK    │──────────────────▶ │ explain why  │───────────────────────▶ │ ALLOWED  │
  └─────────┘                    └──────────────┘ ──────┐                 └──────────┘
                                                        │ "Don't allow"
                                   Android: ASK again   │ iOS / browser / "never":
                                   (once more)          ▼
                                                  ┌──────────┐  only the Settings app
                                                  │ BLOCKED  │  can change this now
                                                  └──────────┘
          and separately:  OFF = location switched off for the whole device
```

`device.py` boils the plugin's statuses down to those four (`Access.ALLOWED`, `ASK`, `BLOCKED`, `OFF`), and `access_card()` in `device_ui.py` shows the right message and the **one** useful button for each.

The rules every good app follows:

- **Check without asking** at startup (`get_permission_status()` never prompts). **Ask from a tap**, after a sentence that says why. A prompt with no explanation, at startup, gets "Don't allow". In a browser, a request that doesn't come from a click may simply never be answered.
- **Ask for as little as you can.** Location "while in use", not "always". The camera with `enable_audio=False`, so you don't ask for the microphone too.
- **"No" must not break the app.** The field journal saves an entry without a location. The camera screen offers a file instead.
- **You get one or two chances.** Android lets you ask again after the first "no"; after the second it's "don't ask again". iOS gives one chance. A browser remembers "Block" for the site. After that, `request_permission()` returns `DENIED_FOREVER` without showing anything: send the user to Settings (`open_app_settings()`; in a browser, explain the site settings).
- **They come back.** Users go to Settings and return. Example 06 checks again when the app is resumed:

  ```python
  async def changed(e: ft.AppLifecycleStateChangeEvent):
      if e.state == ft.AppLifecycleState.RESUME:
          await check()
  page.on_app_lifecycle_state_change = changed
  ```

**Shipping the app** (Module 19) needs one more thing: the app must *declare* the permissions it may ask for, or the system won't even show the prompt. In `pyproject.toml`:

```toml
[tool.flet]
permissions = ["location", "camera"]          # bundles for Android, iOS and macOS

[tool.flet.ios.info]                          # optional: your own text in the iOS prompt
NSLocationWhenInUseUsageDescription = "Used to stamp journal entries with where you were."
NSCameraUsageDescription = "Used to take photos for your journal."
```

During development the Flet app has already declared them, which is why everything works without this.

### 1.5 Location

```python
geo = ftg.Geolocator()
status = await geo.get_permission_status()       # never prompts
status = await geo.request_permission()          # prompts, if it still may
p = await geo.get_current_position()             # fresh; may take seconds
p = await geo.get_last_known_position()          # instant, may be old, None if none; not in a browser
p.latitude, p.longitude, p.accuracy, p.timestamp, p.altitude, p.speed, p.mocked
```

**A fix is a circle, not a point.** `accuracy` is a radius in metres: the true position is *probably* inside it. Outdoors with satellites, 3 to 10 m. Indoors, 20 to 50 m. A laptop using Wi-Fi: anything from 20 m to several kilometres. Always show it, and never treat a rough fix as precise. The exercise refuses to say "found" when the fix is rougher than the checkpoint's radius.

**Last known, then current.** `get_current_position()` can take several seconds (the phone may have to find satellites). Show `get_last_known_position()` straight away, labelled with its age, and replace it when the fresh fix arrives.

**Following the user.** Setting `on_position_change` starts a stream of positions; setting it back to `None` stops it. `GeolocatorConfiguration(accuracy=..., distance_filter=10)` asks for an update only after moving 10 m. **High accuracy and a stream cost battery**: stop the stream when the screen doesn't need it (an effect's cleanup is the right place).

**Distances.** Latitude and longitude are angles, so you can't subtract them and call the result metres. The **haversine formula** gives the distance along the Earth's surface:

```python
def distance_m(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6_371_000 * math.asin(math.sqrt(a))      # Earth's radius in metres
```

It treats the Earth as a sphere, so it's off by up to about 0.5%: far less than a phone's accuracy. The plugin has the same thing, `await geo.distance_between(...)`; Example 02 shows both side by side. And the other direction, "the point 100 m north of here", is `offset()` in `device.py`: one degree of latitude is always about 111 km, but one degree of longitude shrinks towards the poles (111 km × cos(latitude)).

**Privacy.** A location history says where someone lives, works and sleeps. Ask only when the feature needs it, keep it on the device unless the user chose to share it, and round it when you don't need metres (`format_coords(..., places=2)` is about 1 km).

### 1.6 The camera

```python
camera = fc.Camera(ref=camera_ref, expand=True)          # 1. put the control on the page
cams = await camera_ref.current.get_available_cameras()  # 2. which cameras? (front, back, external)
await camera_ref.current.initialize(cams[0], fc.ResolutionPreset.MEDIUM, enable_audio=False)  # 3. asks permission
data = await camera_ref.current.take_picture()           # 4. JPEG bytes
ft.Image(src=data)                                       # 5. show them; save_photo(data) keeps them
```

- `initialize()` needs the control to exist on the client, so call it in an **effect** (after the first render), not while building the tree.
- Saying no to the permission, or a camera that's busy in another app, makes `initialize()` **raise**. Catch it and offer Plan B: `ft.FilePicker().pick_files(file_type=IMAGE, with_data=True)` gives you the bytes of an image the user chooses (a desktop gives a `path` instead of bytes: read the file).
- `set_description(camera)` switches cameras. Zoom and flash exist on phones; a browser answers "not implemented", so show those controls only where the call succeeds (Example 03).
- **Photos are files.** Save the bytes in the data folder (Module 14) and keep only the file name in SQLite. Big blobs in a table slow down every query that touches it. Write to a `.tmp` file and `os.replace` it, as always.

### 1.7 Motion sensors

```text
        y (up the screen)
        ▲
        │   z (out of the screen, towards you)
        │  ╱
        │ ╱
        └──────▶ x (right)
```

| Sensor              | Measures                                    | Lying flat, still     |
| ------------------- | ------------------------------------------- | --------------------- |
| `Accelerometer`     | m/s² along x, y, z, **including gravity**   | about (0, 0, 9.8)     |
| `UserAccelerometer` | the same, gravity removed: just your pushes | about (0, 0, 0)       |
| `Gyroscope`         | turning speed around each axis, rad/s       | about (0, 0, 0)       |
| `Magnetometer`      | the magnetic field, µT (a compass)          | depends where you are |
| `ShakeDetector`     | counts shakes (`on_shake`)                  |                       |

```python
acc = ft.Accelerometer(on_reading=handler, on_error=errors, interval=ft.Duration(milliseconds=200))
def handler(e: ft.AccelerometerReadingEvent): e.x, e.y, e.z, e.timestamp
acc.enabled = False; acc.update()            # pause: sensors cost battery
```

**A spirit level** is just gravity spreading from z onto x and y as you tilt: `math.degrees(math.atan2(x, z))` is the left-right tilt.

**Readings are noisy.** A **low-pass filter** keeps the slow part (how the phone is held) and drops the jitter:

```python
smooth = smooth + k * (reading - smooth)      # k small: steady but slow; k = 1: no smoothing
```

**Readings are fast.** Each sensor can send 5 to 50 readings a second. If every reading calls a state setter, the app re-renders (and sends a patch to the client) 200 times a second. Instead, store the latest reading in a **ref** (which doesn't re-render), and redraw from the refs on a timer, 10 times a second. Example 04 shows both numbers: readings per second arriving, redraws per second sent.

`interval` is a request: phones treat it as a suggestion and browsers ignore it.

### 1.8 Notifications and other services

Module 11's SnackBars and Banners only work while the user is looking at your app. A **system notification** appears in the notification shade even when they aren't.

```python
notes = ftn.Notifications(on_tap=lambda e: print(e.payload))
ok = await notes.request_permissions()                        # from a tap, after saying why
await notes.show(1, title="Upload finished", body="All 8 photos are safe.", payload="upload:done")
await notes.show(1, title="...", body="...")                  # same id: REPLACES notification 1
await notes.schedule(2, when=timedelta(minutes=30), title="Time to water the plants")
await notes.cancel_all()
```

- `show()` is called by **your** code, so your code must be running: fine for "your upload finished" while the app is in the background.
- `schedule()` hands the notification to the **system**, which delivers it even if your app has closed. Android, iOS, macOS and Windows only.
- In a browser: https or localhost only (`flet run --web` is localhost).
- Don't notify for everything. A notification interrupts someone's day: one they didn't want is a reason to switch them all off.

The rest, all in core Flet:

| Service                               | What for                             | Calls                                                                                                 |
| ------------------------------------- | ------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| `HapticFeedback`                      | a little buzz to confirm an action   | `light_impact()`, `medium_impact()`, `heavy_impact()`, `selection_click()`, `vibrate()`               |
| `Share`                               | the system share sheet               | `share_text(text)`, `share_files([ft.ShareFile.from_bytes(data, mime_type=..., name=...)], text=...)` |
| `Clipboard`                           | copy and paste                       | `set(text)`, `get()`                                                                                  |
| `Wakelock`                            | keep the screen on (a map, a recipe) | `enable()`, `disable()`, `is_enabled()`                                                               |
| `Battery`                             | level and charging state             | `get_battery_level()`, `get_battery_state()`, `on_state_change`                                       |
| `Connectivity`                        | Wi-Fi, mobile data, offline          | `get_connectivity()`, `on_change`                                                                     |
| `UrlLauncher` (or `url=` on a button) | open a map, a phone number, an email | `url="tel:+15551234"`, `maps_url(lat, lon)`                                                           |

Any of these can be refused: no permission, not on this platform, a browser that won't let you. Wrap each call so a refusal becomes a message, not a crashed handler (`attempt()` in Example 05).

### 1.9 A device layer, and a simulator

You can't test "you've arrived" by carrying your laptop around the block, or test "location blocked" without changing your phone's settings every few minutes. So the screens in Examples 06 and 07 and the exercise don't talk to the plugin. They're handed **a location** with four methods:

```python
await location.access()     # Access.ALLOWED / ASK / BLOCKED / OFF, never prompts
await location.request()    # shows the prompt (if it still may)
await location.fix()        # Fix(lat, lon, accuracy, at), or raises LocationError
location.watch(callback)    # call back with every new Fix; watch(None) stops
```

Two classes in `device.py` have those methods:

- `DeviceLocation`: `flet-geolocator`, the real thing.
- `SimulatedLocation`: a pretend phone. Its knobs (`access_now`, `answer`, `service_on`, `accuracy`, `move(north_m=...)`, `fail_next`) are what a real phone won't let you set. `SimulatorPanel` in `device_ui.py` puts them on the screen.

This is Module 15's dependency injection. The **composition root** (`main()`) decides which one the app gets:

```python
location = DeviceLocation() if support(page).mobile else SimulatedLocation()
page.render_views(App, location)
```

The same trick makes the logic testable without any screen: `python examples/device.py` drives the simulator through every permission case.

### 1.10 Running on your phone

1. Install the **Flet** app (Google Play or the App Store). The phone and your computer must be on the **same Wi-Fi network**.
2. `flet run --android examples/01_what_can_it_do.py` (or `--ios`). Scan the QR code with the phone; the app opens your project.
3. Edit and save: the app reloads, as on the desktop. `print()` output appears in your terminal, on the computer.
4. If the phone can't connect: a campus network may block devices from seeing each other. Try a phone hotspot with the laptop connected to it.

### 1.11 New tools in this module

| Tool                                                                                                                                                                                       | What it's for                                               |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------- |
| `page.platform`, `page.platform.is_mobile()`, `page.web`                                                                                                                                   | Which client is this?                                       |
| `ft.FletUnsupportedPlatformException`                                                                                                                                                      | What Flet raises when you create something the client lacks |
| `ftg.Geolocator`, `get_permission_status`, `request_permission`, `get_current_position`, `get_last_known_position`, `is_location_service_enabled`, `open_app_settings`, `distance_between` | Location                                                    |
| `on_position_change`, `GeolocatorConfiguration(accuracy=, distance_filter=)`                                                                                                               | Follow the user                                             |
| `fc.Camera`, `get_available_cameras`, `initialize`, `take_picture`, `set_description`, `set_zoom_level`, `set_flash_mode`                                                                  | Camera                                                      |
| `ft.FilePicker().pick_files(file_type=IMAGE, with_data=True)`                                                                                                                              | Plan B: choose an image                                     |
| `ft.Image(src=bytes)`                                                                                                                                                                      | Show a photo you have as bytes                              |
| `ft.Accelerometer`, `ft.UserAccelerometer`, `ft.Gyroscope`, `ft.Magnetometer`, `ft.ShakeDetector`                                                                                          | Motion; `on_reading`, `on_error`, `interval`, `enabled`     |
| `ftn.Notifications`, `request_permissions`, `show`, `schedule`, `cancel_all`, `on_tap`                                                                                                     | System notifications                                        |
| `ft.HapticFeedback`, `ft.Share`, `ft.ShareFile.from_bytes`, `ft.Clipboard`, `ft.Wakelock`, `ft.Battery`, `ft.Connectivity`                                                                 | Other device services                                       |
| `page.on_app_lifecycle_state_change`, `ft.AppLifecycleState.RESUME`                                                                                                                        | The user came back to the app                               |
| `[tool.flet] permissions = [...]` in `pyproject.toml`                                                                                                                                      | Declare permissions for a built app (Module 19)             |
| `support`, `Access`, `Fix`, `LocationError`, `DeviceLocation`, `SimulatedLocation`, `distance_m`, `offset`                                                                                 | This module's `device.py`                                   |

---

## 2. The examples

| #   | File                                                                                     | Topic                                                                                                                                             |
| --- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| —   | [`examples/device.py`](examples/device.py)                                               | `support()`, `Access`, `Fix`, `DeviceLocation`, `SimulatedLocation`, `distance_m`, `offset`, `save_photo` (`python examples/device.py` checks it) |
| —   | [`examples/device_ui.py`](examples/device_ui.py)                                         | `SimulatorPanel`, `access_card`, `use_simulator`                                                                                                  |
| —   | [`examples/journal_store.py`](examples/journal_store.py)                                 | The field journal's SQLite store (`python examples/journal_store.py` checks it)                                                                   |
| 01  | [`examples/01_what_can_it_do.py`](examples/01_what_can_it_do.py)                         | Which client is this, what does it support; battery and network                                                                                   |
| 02  | [`examples/02_location.py`](examples/02_location.py)                                     | The raw geolocator API: permission, last known, current, follow me                                                                                |
| 03  | [`examples/03_camera.py`](examples/03_camera.py)                                         | Preview, switch cameras, take photos, Plan B                                                                                                      |
| 04  | [`examples/04_motion_sensors.py`](examples/04_motion_sensors.py)                         | A spirit level, pushes, turning, shakes, a compass; smoothing; redraw rate                                                                        |
| 05  | [`examples/05_notifications_and_services.py`](examples/05_notifications_and_services.py) | Notifications now, replaced, scheduled, after a job; haptics, share, clipboard, wakelock                                                          |
| 06  | [`examples/06_device_layer.py`](examples/06_device_layer.py)                             | One screen, the real phone or the simulator; every permission case                                                                                |
| 07  | [`examples/07_field_journal.py`](examples/07_field_journal.py)                           | **Field journal**: everything together                                                                                                            |

Run each in more than one place: `flet run` (desktop), `flet run --web` (browser), `flet run --android` (phone). Saved files go to `examples/.flet/storage/data/`, on your computer.

---

### Example 01: What can this device do?

- Run it on the desktop, in a browser and on your phone. Compare the "Running in" card and the table.
- Unplug your laptop's charger, or switch Wi-Fi off and on. The cards update by themselves: which handlers do that?
- On the desktop, press **Create ft.Accelerometer()**. Read the exception. Then find the line in `Sensors()` (Example 04) that stops this from happening there.
- In a browser on a laptop, "Motion sensors" has a tick. Why might Example 04 still show no readings?

---

### Example 02: Location, step by step

- In a browser (`flet run --web`), press **Check**: `DENIED` before you've been asked. Press **Current**: the browser asks. Choose **Block**, then **Check** again: `DENIED_FOREVER`. Undo it with the icon left of the address bar.
- On your phone: deny once, press **Ask** again (Android asks a second time; iOS doesn't), then **App settings**.
- Compare **Low** and **High** accuracy: the time it took and the ± value. Indoors and outdoors.
- Turn on **Follow me** on your phone, outdoors, and walk 50 m. Each row shows the distance from the reading before, measured twice. Why don't the two numbers agree exactly? (Hint: what radius does each use for the Earth?)
- Try each distance filter. Which gives fewer rows? Why does that save battery?

---

### Example 03: The camera (and a Plan B)

- Run it with `--web` to use your laptop's webcam, and with `--android`. Take a few photos; tap a thumbnail.
- Look in `examples/.flet/storage/data/photos/`. When you ran it on the phone, why are the photos on your **computer**?
- On a phone with two cameras, switch between them. Try zoom and flash. Why don't those controls appear in the browser?
- Say no to the camera permission (or block it in the browser). What do you get instead?
- Run it on the desktop: Plan B only. Find the two lines in `App` that decide.

---

### Example 04: Motion sensors

Run it on your phone (`flet run --android examples/04_motion_sensors.py`).

- Lay the phone flat on a table: the bubble is in the middle, and `|a|` is about 9.8. Tilt it: the bubble floats to the high side, like a real level.
- Slide **Smoothing k** to 1, then to 0.02. What changes?
- Compare "readings/s arriving" with "redraws/s". Choose **Fast (20 ms)**. Readings go up; redraws don't. Read `redraw()` and the `on_acc` handler: which one calls a state setter?
- Shake it: the counter goes up and the phone buzzes.
- **Pause the sensors**: readings stop. Why does a real app pause them when the screen isn't visible?
- Lay the phone flat and turn it: the compass. (On iPhone and Android only: the browser has no magnetometer.)

---

### Example 05: Notifications and other services

- Press **Allow notifications**, then **Show now**. Then **Replace it**: one notification changes instead of a second one appearing.
- Press **Start an 8-second job** and switch to another app or tab straight away. The notification arrives while you're away. Tap it: the log shows its payload.
- On a phone or a Mac: press **In 10 seconds** and **close the app**. It still arrives. Who sent it?
- Try the haptic buttons on a phone, then on a laptop. Then share, copy, and keep the screen on.
- Some of these fail in some places (the clipboard in a browser tab without focus, the wakelock in a browser that refuses). Find `attempt()`. What would happen without it?

---

### Example 06: A device layer

- With the **Simulator**: set "When asked, the user taps" to each answer in turn, set "Permission right now" back to **Not asked**, and press **Continue**. Follow the screen through ASK, ALLOWED and BLOCKED. Then switch location services off.
- Press **Get my location**, then **Make the next fix time out** and press it again. The old fix stays on screen, marked as old, with a sentence about the problem.
- Turn on **Follow me** and walk with the arrows. Change the accuracy.
- Switch to **This device**. Same screen, real answers. Read `WhereAmI`: it never imports `flet_geolocator`.
- In a browser, block location, switch to another tab, unblock it in the site settings, and come back. What makes the screen notice?

---

### Example 07: Field journal (practical application)

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Field journal             🧪 │        │ ✕  New entry           Save  │
  │ ⌖ You are here ± 5 m         │        │ ┌──────────────────────────┐ │
  │ ┌──┐ Gate code is on the sign│        │ │      camera preview      │ │
  │ │📷│ just now · here         │  tap + │ │          ( 📷 )          │ │
  │ └──┘                         │  ───▶  │ └──────────────────────────┘ │
  │ ┌──┐ Bench under the big oak │        │  Choose a photo instead      │
  │ │≡ │ 2 h ago · 128 m away    │        │ ┌──────────────────────────┐ │
  │ └──┘                         │        │ │ Note                     │ │
  │ ┌──┐ Bike rack is full by 9  │        │ └──────────────────────────┘ │
  │ │≡ │ yesterday · 161 m away  │        │ Location                     │
  │ └──┘                         │        │ 📍 33.87422° N, 98.52140° W  │
  │                          (+) │        │    ± 5 m · good (satellite)  │
  └──────────────────────────────┘        └──────────────────────────────┘
```

- On the desktop or in a browser, the app uses the **simulator**: press **Add sample entries**, then the flask icon, set Permission to **Allowed**, and walk with the arrows. The distances change as you go.
- Press **+**. Take a photo (or choose one), write a note, press **Continue** for the location, and **Save**. The new entry is "here".
- Say no to location (simulator: "Don't allow, ever"), and save an entry anyway: "no location". Nothing broke.
- Open an entry: **Open in a map**, **Share** (on a phone: send it to yourself), **Delete**, then **Undo** in the SnackBar.
- Run it on your phone: `flet run --android examples/07_field_journal.py`. Now it's `DeviceLocation` and the real camera. Find the line in `main()` that chose.
- Read `JournalStore.add()`. Why does it write the photo file **before** inserting the row, and what happens to the file if the insert fails?

---

## 3. Common mistakes

| Symptom                                                             | Cause                                                                                                 | Fix                                                                            |
| ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| `FletUnsupportedPlatformException` at startup on the desktop        | A sensor or camera created without checking                                                           | `support(page)` first; create only what exists                                 |
| After adding a camera on the desktop, nothing updates any more      | The unsupported control stays in the tree and every update fails                                      | Never put `fc.Camera` on the page unless `s.camera`                            |
| `ModuleNotFoundError: flet_geolocator`                              | The extension isn't installed in this venv                                                            | `pip install -r requirements.txt`                                              |
| The permission prompt never appears; status stays `DENIED_FOREVER`  | The user (or you, testing) chose "never"; or a built app didn't declare it                            | Settings, or the browser's site settings; `[tool.flet] permissions` for builds |
| The browser never answers `request_permission()`                    | Called at startup, not from a click                                                                   | Ask from a button's handler                                                    |
| Users press "Don't allow" every time                                | Asked at startup with no explanation                                                                  | Explain first; ask when the feature is used                                    |
| The app is stuck after "Don't allow"                                | Only the happy path was written                                                                       | A screen for each of ALLOWED, ASK, BLOCKED and OFF                             |
| The screen still says "blocked" after the user fixed it in Settings | Access was only checked at startup                                                                    | Check again on `AppLifecycleState.RESUME`                                      |
| "You've arrived!" while still 40 m away                             | A rough fix (± 60 m) treated as exact                                                                 | Look at `accuracy`; say "not sure" when it's bigger than your radius           |
| Distances are wildly wrong, or the same east-west as north-south    | Subtracted degrees and called them metres                                                             | `distance_m()` (haversine); longitude degrees shrink with latitude             |
| The battery drains while the app is open                            | High-accuracy position stream or sensors left running                                                 | `distance_filter`; stop the stream in an effect's cleanup; `enabled=False`     |
| The app is sluggish while sensors run                               | A state setter on every reading: hundreds of renders a second                                         | Store readings in a ref; redraw on a 10 Hz timer                               |
| The level jumps around                                              | Raw readings                                                                                          | A low-pass filter                                                              |
| `initialize()` fails with "control not found" or does nothing       | Called while building the tree                                                                        | Call it in an effect, after the first render                                   |
| A shake or notification handler does nothing (or uses old data)     | The service was created once, holding the FIRST render's function, which saw the first render's state | Call the latest function through a ref (the exercise's `latest_take_hint`)     |
| Sharing a photo by path works on the desktop but not the phone      | The path is on your computer; the share sheet is on the phone                                         | `ft.ShareFile.from_bytes(...)`                                                 |
| Notifications don't appear in the browser                           | Not https/localhost, or permission not granted                                                        | `flet run --web` (localhost); `request_permissions()` from a click             |
| A scheduled notification fails in the browser                       | Browsers (and Linux) can't schedule                                                                   | Hide the option there; `show()` from your own code instead                     |
| The phone can't connect to `flet run --android`                     | Different networks, or a network that isolates devices                                                | Same Wi-Fi; or a phone hotspot                                                 |

---

## 4. Exercise: Campus geocache

**Goal:** a treasure hunt that works anywhere. Press **Start here** and four checkpoints are placed around you. The app shows how far the next one is and in which direction, buzzes and sends a notification when you get there, and gives a hint when you ask, or when you shake the phone.

```text
  ┌──────────────────────────────┐        ┌──────────────────────────────┐
  │ Geocache                     │        │ Geocache                     │
  │      (1)  (2)  (3)  (4)      │        │             🏆               │
  │ ┌──────────────────────────┐ │        │   All checkpoints found!     │
  │ │     Checkpoint 1 of 4    │ │        │   Time 6:43 · 1 hint         │
  │ │       The lookout        │ │        │        Score 390             │
  │ │    ➤      71 m           │ │  ...   │   Checkpoint 1: 1:06         │
  │ │           N · 8°         │ │  ───▶  │   Checkpoint 2: 2:16         │
  │ │     🚶 Keep going        │ │        │   Checkpoint 3: 4:28         │
  │ │  Your location ± 5 m     │ │        │   Checkpoint 4: 6:43         │
  │ └──────────────────────────┘ │        │       [ Play again ]         │
  │ 💡 1. Head roughly north.    │        │                              │
  │ [Hint]  or shake your phone  │        │                              │
  └──────────────────────────────┘        └──────────────────────────────┘
```

Start from [`exercise/geocache.py`](exercise/geocache.py). It **runs as it is**: the start screen works, and says "Finish Part A first" when you press Start. On a laptop the simulator panel lets you walk; on your phone it's the real thing.

### Part A: The logic, without a screen

| TODO | What                                                                                                                    |
| ---- | ----------------------------------------------------------------------------------------------------------------------- |
| A1   | `bearing_deg(lat1, lon1, lat2, lon2)`: the direction from 1 to 2, degrees clockwise from north, 0 to 360                |
| A2   | `compass_point(bearing)`: "N", "NE", ... "NW". Each covers 45°; 22.5 is NE; 337.5 up to 22.5 is N                       |
| A3   | `format_distance(m)`: "8 m" below 1000 m, "1.3 km" from 1000 m                                                          |
| A4   | `arrival(distance, accuracy, radius)`: "found", "unsure", "close" or "far" (the rules are in the docstring)             |
| A5   | `build_course(start, course)`: place each `Checkpoint` (metres north and east of the start) on the map, with `offset()` |
| A6   | `next_hint(hints, shown)`: the next hint and the new count; "No more hints." when they're used up                       |
| A7   | `best_fix(fixes, now, max_age_s)`: the most accurate fix that's fresh enough; a tie goes to the newer one               |

The bearing formula (the same quantities as the haversine formula in 1.5):

```text
φ1, φ2 = the two latitudes in radians      Δλ = the difference in longitude, in radians
x = sin(Δλ) · cos(φ2)
y = cos(φ1) · sin(φ2) − sin(φ1) · cos(φ2) · cos(Δλ)
bearing = atan2(x, y), converted to degrees and moved into 0..360
```

Why A7? A phone's fixes jump around, and now and then one is far worse than the rest. Trusting the best recent fix stops a single bad reading from spoiling the arrow. (You'll see a side effect in the simulator: switch the accuracy to "Wi-Fi only" and the card keeps the good ± 5 m fix for up to 30 seconds before it gives in.)

```bash
python exercise/geocache.py --test
```

All 10 checks must **PASS** before Part B. Once they do, Start builds a course, and the hunt screen shows red TODO labels where Part B goes.

### Part B: The app

```bash
flet run exercise/geocache.py
```

| TODO | What                                                                                                                                               | Skills                                       |
| ---- | -------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- |
| B1   | `target_card`: "Checkpoint 2 of 4", the name, the distance (big), an arrow pointing along the bearing, the compass point, the status, the accuracy | `ft.Icon(..., rotate=radians)`, A1-A4 (1.5)  |
| B2   | `announce`: a heavy buzz and a system notification (if allowed); return the SnackBar text                                                          | `HapticFeedback`, `Notifications.show` (1.8) |
| B3   | `hint_area`: the hints shown so far, a Hint button, and "or shake your phone" where that works                                                     | Lists of controls                            |
| B4   | `progress_row`: one circle per checkpoint: a flag when found, outlined for the current one                                                         | Containers, colour roles (Module 07)         |
| B5   | `finish_view`: total time, each checkpoint's time, hints, score (100 each, −10 per hint), Play again                                               | `timedelta`                                  |

`App` is provided. Read it: it follows your position while the hunt runs, keeps the last 10 fixes for `best_fix()`, creates the `ShakeDetector` only where `s.motion` is true, and checks for arrival after every new position. Note how `announce()` runs in a task of its own, and why (the comment says).

**Then go outside with your phone:** `flet run --android exercise/geocache.py`, stand in an open space, and press Start. The course is about 400 m in total.

### What to submit

1. `geocache.py`
2. The output of `python exercise/geocache.py --test` (10/10)
3. Three screenshots: the hunt screen with at least one hint; a "Location too rough to tell" status (simulator: Wi-Fi only, then wait); the finish screen
4. Short answers:
   - **a.** Why does `arrival()` say "unsure" for a distance of 5 m with an accuracy of ± 30 m, instead of "found"?
   - **b.** The `ShakeDetector` is created once, in the first render. What would go wrong if its handler called `take_hint` directly instead of `latest_take_hint.current`?
   - **c.** You run the exercise with `flet run --android`. Where does `build_course()` run: on the phone or the computer? Where do the latitude and longitude come from?
   - **d.** Name two things the app does so that a user who says no to location isn't stuck.

### Grading checklist

- [ ] `--test` passes 10/10
- [ ] The arrow points towards the checkpoint, and the distance and compass point change as you walk (simulator arrows or real feet)
- [ ] The status is "unsure" when the fix is rougher than the radius, and never "found" then
- [ ] Reaching a checkpoint buzzes (phone), shows a SnackBar, sends a notification (if allowed) and moves on to the next one
- [ ] Hints appear one at a time, from the button and from a shake (phone); "No more hints." after the last
- [ ] The progress row shows found, current and remaining checkpoints
- [ ] The finish screen shows the time, each checkpoint's time, hints and score; Play again works
- [ ] Written answers

**Stretch (optional):**
- **A compass arrow:** on a phone, use the `Magnetometer` (Example 04's `heading_degrees`) to turn the arrow so it points the real way, whichever way you're facing: rotate by `bearing − heading`.
- **Your own course:** a "Drop a checkpoint here" button that records the current fix with a name, saved in SQLite, so a friend can play your course.
- **Getting warmer:** a light buzz each time the distance drops below 50, 30 and 20 m.
- **Save the best score** in `SharedPreferences` (Module 07).

---

## 5. Review questions

1. With `flet run --android`, where does your Python code run, where is the GPS, and where are saved files? How does that change in a built app?
2. Why must you check `support(page)` before creating a camera or a sensor, rather than wrapping the creation in `try`?
3. What's the difference between `get_permission_status()` and `request_permission()`? Which can you call at startup?
4. Name the four access cases in `device.py` and the one useful thing a screen can offer in each.
5. Why do apps explain why they need a permission before asking? Why ask from a tap?
6. What does a fix's `accuracy` mean? Give typical values outdoors, indoors and on a laptop.
7. Why can't you subtract latitudes and longitudes to get metres? What does the haversine formula assume?
8. When would you show `get_last_known_position()` first? What must you show with it?
9. How do you start and stop following the user's position? What do `distance_filter` and accuracy have to do with the battery?
10. Why is the camera initialised in an effect and not while building the tree? What happens if the user refuses the camera?
11. Lying flat and still, what does the accelerometer read, and why? What does `UserAccelerometer` read?
12. What does a low-pass filter do? What does a smaller `k` change?
13. Why shouldn't a sensor handler call a state setter on every reading? What does Example 04 do instead?
14. What's the difference between a SnackBar and a system notification? Between `show()` and `schedule()`?
15. What is a device layer, and what does a simulator let you test that a real phone makes hard?

---

## 6. Key terms

| Term                         | Meaning                                                                                                     |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------- |
| **Client**                   | The part of a Flet app that draws the controls and owns the hardware: a window, a browser tab, the Flet app |
| **Extension**                | A Flet package with native code for each platform, e.g. `flet-geolocator`                                   |
| **Service**                  | An invisible Flet object that does something for the page (`Geolocator`, `Battery`, `Share`)                |
| **Permission**               | The user's yes or no to a protected feature: location, camera, notifications                                |
| **Blocked / denied forever** | The user said "never": only the Settings app can change it                                                  |
| **Location services**        | The device-wide switch for location, separate from each app's permission                                    |
| **Fix**                      | One location reading: latitude, longitude, accuracy, time                                                   |
| **Accuracy**                 | The radius, in metres, within which the true position probably is                                           |
| **GNSS / GPS**               | Satellite positioning: the most accurate source, outdoors                                                   |
| **Position stream**          | A series of fixes delivered as the device moves                                                             |
| **Distance filter**          | Report a new position only after moving this many metres                                                    |
| **Haversine formula**        | The distance between two latitude/longitude points along a sphere                                           |
| **Bearing**                  | The direction from one point to another, in degrees clockwise from north                                    |
| **Accelerometer**            | Measures acceleration along x, y, z, including gravity                                                      |
| **Gyroscope**                | Measures how fast the device is turning                                                                     |
| **Magnetometer**             | Measures the magnetic field: a compass                                                                      |
| **Low-pass filter**          | Smoothing that keeps slow changes and removes jitter                                                        |
| **Haptic feedback**          | A short vibration that confirms an action                                                                   |
| **System notification**      | A message shown by the operating system, outside your app                                                   |
| **Share sheet**              | The system's "send this to..." menu                                                                         |
| **Wakelock**                 | Keeping the screen from turning off                                                                         |
| **Device layer**             | A small interface between screens and the device, so either can change without the other                    |
| **Simulator**                | A stand-in for a device, with knobs you can set, for building and testing on a laptop                       |

---

## 7. Completion checklist

- [ ] Ran Example 01 on the desktop, in a browser and on a phone, and compared the tables
- [ ] Saw `DENIED`, `DENIED_FOREVER` and `WHILE_IN_USE` in Example 02, and followed a walk
- [ ] Took photos in Example 03, found them on the computer, and used Plan B
- [ ] Levelled a phone, smoothed the readings and shook it in Example 04
- [ ] Got a notification while away from the app, and a scheduled one after closing it (Example 05)
- [ ] Took the simulator through every access case in Example 06
- [ ] Used Example 07 on a phone, outdoors, and shared an entry
- [ ] Exercise submitted

**Next:** [Module 17: Real-Time Communication](../T17-Real-Time-Communication/). So far each phone has only talked to itself (and, in Module 12, asked a server for things). Next: several phones sharing one live game, with every move showing up on every screen at once.

## References

- [Flet: Testing on Android and iOS (the Flet app)](https://docs.flet.dev/getting-started/testing-on-mobile/)
- [Flet: Built-in extensions](https://docs.flet.dev/extend/built-in-extensions/)
- [Flet: Geolocator](https://docs.flet.dev/services/geolocator/)
- [Flet: Camera](https://docs.flet.dev/controls/camera/)
- [Flet: Notifications](https://docs.flet.dev/services/notifications/)
- [Flet: PermissionHandler](https://docs.flet.dev/services/permissionhandler/)
- [Flet: Accelerometer](https://docs.flet.dev/services/accelerometer/), [Gyroscope](https://docs.flet.dev/services/gyroscope/), [Magnetometer](https://docs.flet.dev/services/magnetometer/), [ShakeDetector](https://docs.flet.dev/services/shakedetector/)
- [Flet: HapticFeedback](https://docs.flet.dev/services/hapticfeedback/), [Share](https://docs.flet.dev/services/share/), [Clipboard](https://docs.flet.dev/services/clipboard/), [Wakelock](https://docs.flet.dev/services/wakelock/), [Battery](https://docs.flet.dev/services/battery/), [Connectivity](https://docs.flet.dev/services/connectivity/)
- [Flet: FilePicker](https://docs.flet.dev/services/filepicker/)
- [Flet: Publishing, permissions](https://docs.flet.dev/publish/#permissions)
- [Android: Request location permissions](https://developer.android.com/develop/sensors-and-location/location/permissions)
- [Android: App permissions best practices](https://developer.android.com/privacy-and-security/minimize-permission-requests)
- [Android: Sensor coordinate system](https://developer.android.com/develop/sensors-and-location/sensors/sensors_overview#sensors-coords)
- [Apple: Requesting authorization to use location services](https://developer.apple.com/documentation/corelocation/requesting-authorization-to-use-location-services)
- [MDN: Geolocation API](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation_API)
- [MDN: Notifications API](https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API)
- [Movable Type Scripts: Calculate distance, bearing and more between latitude/longitude points](https://www.movable-type.co.uk/scripts/latlong.html)
