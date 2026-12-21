<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T19-Building-and-Deployment
name: T19-Building-and-Deployment
title: Building and Deployment
description: From flet run to an app people install. Where the Python runs in each
  case (window, browser tab, Pyodide, a phone); the project layout and pyproject.toml;
  icons and splash screens; versions and build numbers; flet publish and flet build
  web, and what a browser can't keep; flet build apk and aab, adb, the emulator and
  logcat; signing keys and why updates need the same one; permissions; iOS and desktop
  builds; release hygiene (a log file, an About sheet, a can't-start screen); package
  the inventory manager as a standalone mobile app, and ship the habit tracker.
category: Assignments
date_due:
  month: 4
  day: 28
  year: 2027
  hour: 2359
```

</details>

# Module 19: Building and Deployment

<center><img src="./images/progress-19.svg" width="600"></center>

**Practical application:** a standalone mobile application (the inventory manager from Modules 15 and 18, built into an Android app that installs and runs with no computer attached)

> **Time:** 5 hours, plus the first build's downloads (about 13 GB; start them early, section 1.6)
> **You need:** Module 07 (`SharedPreferences`, themes), Module 14 (the data folder, SQLite, the habit tracker), Module 15 (the inventory manager's layers), Module 16 (permissions), and Module 18 (the inventory tests, logging). An Android phone with a USB cable helps but isn't required: the Android emulator works.

---

## Learning objectives

By the end of this module you can:

1. Explain where your Python code runs with `flet run`, `flet run --web`, a published website and a built app, and what changes for files, `print()` and the network in each.
2. Lay out a Flet project for building (`pyproject.toml`, `src/main.py`, `src/assets/`) and say exactly what goes into the app.
3. Give an app its name, bundle id, icon and splash screen.
4. Number releases: a **version** for people and a **build number** for the store, and read both inside the app.
5. Publish a Flet app as a static website, and say what a browser can and can't keep.
6. Build an Android app (`flet build apk`, `aab`), install it with `adb`, run it in the emulator and read its log.
7. Sign a release, keep the key safe, and explain why an update must be signed with the same key.
8. Declare the permissions a built app needs, and describe what iOS and desktop builds require.
9. Make an app supportable once it leaves your computer: a log file, an About sheet with "Copy details", and a screen instead of a crash when it can't start.
10. Check a project before a build, and ship an update that keeps the user's data.

---

## 1. Background

### 1.1 From `flet run` to an app

Since Module 00 you have started apps with `flet run`. That needs Python, Flet and your code on **your** computer. A user has none of that. They have a phone, or a browser, and they expect to tap an icon.

Flet always has two halves: **your Python code** and a **client** that draws the screen (Module 16, 1.1). Building an app means deciding where each half lives:

| How you start it                 | Python runs...                                | The screen is drawn by...       | `sys.platform`          |
| -------------------------------- | --------------------------------------------- | ------------------------------- | ----------------------- |
| `flet run main.py`               | on your computer                              | a desktop window                | `darwin`, `win32`, `linux` |
| `flet run --web main.py`         | on your computer (a server)                   | a browser tab                   | your computer's         |
| `flet publish` / `flet build web` | **in the browser** (Pyodide, Python compiled to WebAssembly) | the same browser tab | `emscripten`          |
| `flet build apk` / `ipa`         | **inside the app, on the phone**              | the app                         | `android`, `ios`        |
| `flet build macos` / `windows` / `linux` | inside the app, on that computer      | the app                         | the computer's          |

The last three are **standalone**: no `flet run`, no server, no Python installed. The app carries its own Python. Example 01 shows all of this on one screen. Run it every way you can and compare.

What changes when your code moves:

- **No terminal.** `print()` and tracebacks go nowhere you can see. A built app writes `print()` to a file (`FLET_APP_CONSOLE`), and on Android also to the phone's log (`adb logcat`). Your users will never see either (1.9).
- **Files go somewhere else.** Each app gets its own data folder, `FLET_APP_STORAGE_DATA` (Module 14). On Android it's `/data/user/0/<bundle id>/files/data`. In a browser it's in **memory**, and a reload loses it (1.5).
- **`localhost` is the phone.** A built app's `http://127.0.0.1:8000` means the phone itself, not your laptop (Modules 12 and 17).
- **Your code is packaged.** The app contains `main.pyc` (compiled Python), not your `.py` files, and only what is inside the app folder.

### 1.2 The project: `pyproject.toml` and `src/`

`flet build` expects this layout (`flet create my-app` makes it for you):

```text
inventory/                  the project folder: you run flet build here
├── pyproject.toml          name, version, dependencies, and every build setting
├── src/                    the APP FOLDER: this, and only this, is packaged
│   ├── main.py             flet build starts main.py's main(page)
│   ├── release.py          your other modules and packages
│   ├── inventory/
│   └── assets/             icon.png, splash.png, fonts, images (Module 02)
└── tests/                  NOT packaged: it's outside src/
```

```toml
[project]
name = "inventory"                  # lowercase, words joined by -
version = "1.0.0"                   # what users see (1.4)
description = "Stock for a school workshop."
requires-python = ">=3.10"
dependencies = [
    "flet==1.1.4",                  # pin it: the app must get the Flet you tested with
]

[tool.flet]
org = "edu.example"                 # a reverse domain: the bundle id is edu.example.inventory
product = "Inventory"               # the name under the icon
company = "Example School"
copyright = "Copyright © 2026 Example School"
build_number = 1                    # +1 for every build you hand to anyone (1.4)

[tool.flet.app]
path = "src"                        # REQUIRED with src/: without it, "main.py not found"
```

The **bundle id** (Android: *application id*, the *package*) is `org` + `.` + the project name, lowercased, with `-` turned into `_`: `edu.example.where_am_i`. It's the app's identity on the phone and in the store. The data folder, the permissions and updates all belong to it. **Choose it once:** change it and the phone sees a different app, with none of the old one's data. Use a domain you or your school control, plus your own name: `edu.msu.jsmith.habits`. Each part must start with a letter, and only `a-z`, `0-9` and `_` are allowed.

**What goes into the app:** everything in the app folder, except:

- hidden files and folders (`.flet`, `.venv`, `.env`, `.git`), virtual environments anywhere, and `__pycache__`;
- `build/` (where the build itself happens);
- anything you list in `[tool.flet.app] exclude = ["docs"]`.

So a test database in `src/`, a 40 MB video in `src/assets/`, or a signing key in `src/keys/` **goes into the app**, and anyone can unzip it. Keep `src/` for what the app needs at run time.

**Dependencies** are installed fresh **for the target** (an Android phone, a browser) from `[project] dependencies`, not copied from your virtual environment. Pure-Python packages work everywhere. Packages with compiled parts (numpy, Pillow) need a version built for that platform. Flet's package index has many, and `flet build` says when one is missing. Extensions such as `flet-geolocator` (Module 16) are dependencies too, and their native part is built into the app.

### 1.3 Icons and the splash screen

Put **one** picture in `src/assets/` and `flet build` makes every size every platform needs (dozens of files):

| File                         | What it's for                                                          |
| ---------------------------- | ---------------------------------------------------------------------- |
| `icon.png` (or `icon.svg`)   | The app icon. Square, at least 1024 × 1024, transparent, the shape filling the canvas; the build adds each platform's margin and mask |
| `splash.png`                 | Shown while Python starts (about a second on a phone). Same rules      |
| `icon_android.png`, `icon_ios.png`, `icon_web.png`... | A different picture for one platform (optional) |

```toml
[tool.flet.splash]
color = "#ECEFF1"                   # behind splash.png
dark_color = "#263238"              # the same, in dark mode
```

No icon gives you Flet's logo. Test the icon **small**: on a home screen it's 48 pixels wide, and a detailed drawing turns into a smudge. Two or three letters on a strong colour is a respectable first icon. [`tools/make_icon.py`](tools/make_icon.py) draws exactly that:

```bash
python tools/make_icon.py examples/04_inventory_app/src/assets --text Inv --color "#455A64" --splash-text Inventory
```

### 1.4 Versions and build numbers

An app has **two** numbers:

| Number           | Where it's set                        | Who reads it  | Rule                                                        |
| ---------------- | ------------------------------------- | ------------- | ----------------------------------------------------------- |
| **Version**      | `[project] version = "1.2.0"`         | people        | `major.minor.patch`: patch = fixes, minor = new features, major = big or breaking changes |
| **Build number** | `[tool.flet] build_number = 7`        | the phone, the store | A whole number. **Every** build you hand out gets a bigger one |

Android calls them *versionName* and *versionCode*. The phone uses the build number to decide what's newer: installing build 1 over build 2 is **refused** (`INSTALL_FAILED_VERSION_DOWNGRADE`), and a store refuses an upload that reuses a number. Two test builds of 1.0.0 for your friends? Builds 1 and 2, both version 1.0.0.

The command line wins over the file: `flet build apk --build-number 8 --build-version 1.2.1`. Keep them in the file, so the project says what it is.

The app can read **its own** version, so never type it a second time in your code:

```python
info = await page.get_package_info()        # 1.2.0 7 edu.example.release_ready
print(info.version, info.build_number, info.package_name)
```

Under `flet run` this gives the Flet client's version (1.1.0), not your app's. Only a built app knows its own.

### 1.5 The web: `flet publish` and `flet build web`

The easiest way to hand someone your app is a link. A Flet app can become a **static website**: a folder of files that any web host can serve (GitHub Pages, your school's web space, Netlify), with no Python on the server at all. The browser downloads Pyodide and runs your Python itself.

```bash
cd examples/01_where_am_i
flet publish src/main.py              # dist/: about 26 MB, no Flutter needed
flet serve dist                       # try it: http://localhost:8000

flet build web                        # build/web/: the same idea, built by Flutter (needs the toolchain, 1.6)
```

`flet build web` uses the same `pyproject.toml` as your other builds (icon, splash, version). `flet publish` needs only `flet-cli`, so it's the quick one. Both download Pyodide and fonts from a CDN when the page opens. Add `--no-cdn` for a site that works with no internet. Hosting in a subfolder (`https://you.github.io/habits/`)? Add `--base-url /habits/`. A host that only serves files as they are (GitHub Pages) can't answer `/week` for an app with routes (Module 09): add `--route-url-strategy hash` and the URLs become `/#/week`.

What the browser changes:

| | On a computer or a phone | In the browser (Pyodide) |
| --- | --- | --- |
| Files in the data folder | Kept | **In memory: gone after a reload** |
| `SharedPreferences` | Kept | Kept (the browser's `localStorage`) |
| SQLite (`sqlite3`) | Works, kept | Works, **gone after a reload** (it's a file) |
| Network | Anything (`httpx`, sockets) | Only what the browser allows; the server must allow other sites (CORS) |
| Packages | Any with a build for the platform | Pure Python, or ones Pyodide provides |
| First start | About a second | Several seconds (Pyodide is downloaded) |

Example 02 makes the first row visible. The habit tracker (the exercise) shows the third: it **works** as a website, until you press reload. If a web version matters, keep data in `SharedPreferences` or on a server (Modules 12 and 17). Otherwise ship it as an app.

(There's a third way: run `flet run --web` on a server you rent, so Python stays on the server and the browser only draws. That's a **dynamic website**: every user's taps travel to your server. See [Flet: Dynamic website](https://flet.dev/docs/publish/web/dynamic-website/).)

### 1.6 Android: build, install, run, read the log

**The toolchain.** An Android build needs Flutter, a Java JDK and the Android SDK. You don't install them yourself: the first `flet build apk` downloads all three into your home folder (accepting the Android SDK licences for you, so read them at [developer.android.com](https://developer.android.com/studio/terms)):

| What           | Where                       | Size      |
| -------------- | --------------------------- | --------- |
| Flutter        | `~/flutter/<version>`       | about 4 GB |
| JDK 17         | `~/java/`                   | 0.3 GB    |
| Android SDK    | `~/Android/sdk`             | about 4 GB |
| Gradle's cache | `~/.gradle`                 | about 4 GB, after the first build |
| Each project's `build/` | next to `pyproject.toml` | about 2 GB (delete it with `flet clean`) |

Have about **15 GB** free. The first build takes a long time (the downloads, then about 5 minutes). Later builds take about a minute and a half. Start the first one early, and do something else.

```bash
cd examples/04_inventory_app
flet build apk                         # build/apk/inventory.apk  (about 145 MB)
```

**Install it.** `adb`, the Android Debug Bridge, is in the SDK: `~/Android/sdk/platform-tools/adb` (add that folder to your `PATH`).

- **A real phone:** Settings ▸ About phone ▸ tap *Build number* seven times to unlock *Developer options*, turn on **USB debugging**, plug it in, and allow the computer when the phone asks. (Or copy the APK to the phone and open it; allow "install unknown apps" for the app you opened it with.)
- **The emulator:** a whole Android phone in a window. The easy way is Android Studio ▸ *Device Manager*. Without Android Studio, install it once from the SDK (another 3 to 4 GB), create a phone, and start it:

```bash
export JAVA_HOME=~/java/<version>/Contents/Home        # the JDK from above (Linux, Windows: ~/java/<version>)
T=~/Android/sdk/cmdline-tools/<version>/bin             # look in the folder for the version
IMAGE="system-images;android-35;google_apis;arm64-v8a"  # Intel or AMD computer: ...;x86_64
$T/sdkmanager "emulator" "$IMAGE"
$T/avdmanager create avd -n course_phone -d pixel_7 -k "$IMAGE"
~/Android/sdk/emulator/emulator -avd course_phone &     # the phone appears in a window
flet emulators                                          # lists it
```

```bash
adb devices                            # is a phone or an emulator connected?
adb install -r build/apk/inventory.apk # -r: replace the app if it's already there (an update)
adb logcat -s flet.python              # what the app print()s, live; Ctrl+C to stop
adb uninstall edu.example.inventory    # remove it, and ALL its data
```

**APK or AAB?**

| Format                         | Size (these apps)          | For                                                    |
| ------------------------------ | -------------------------- | ------------------------------------------------------ |
| `flet build apk`               | 145 MB: one file with the code for every kind of phone CPU | Installing yourself; sending to testers |
| `flet build apk --split-per-abi` (or `split_per_abi = true`) | about 50 MB each, one per CPU type (`arm64-v8a` for almost every phone today) | Sending to testers, smaller |
| `flet build aab`               | about 100 MB uploaded; each phone downloads only its part | **Google Play** (it only accepts AAB) |

### 1.7 Signing: the key is the app's identity

Every Android app is **signed**: a cryptographic signature that says who built it. A phone installs an **update** only if it's signed with the **same key** as the app it replaces. Otherwise:

```text
adb: failed to install inventory.apk: Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE:
     Existing package edu.example.inventory signatures do not match newer version; ignoring!]
```

With no key configured, `flet build` signs with a **debug key** that Flutter made on your computer (`CN=Android Debug`). That's fine for trying things, but it's a different key on every computer, and stores refuse it. A release needs **your own** key, in a **keystore** file. Make one, once (`keytool` is in the JDK from 1.6: `$JAVA_HOME/bin/keytool`):

```bash
keytool -genkey -v -keystore ~/keys/upload-keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias upload
```

Tell the build where it is in `pyproject.toml`, but give the **passwords** to the build in environment variables, never in a file:

```toml
[tool.flet.android.signing]
key_store = "/Users/you/keys/upload-keystore.jks"    # OUTSIDE the project
key_alias = "upload"
```

```bash
export FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD='...'   # or read -s, or your CI's secrets
export FLET_ANDROID_SIGNING_KEY_PASSWORD='...'
flet build apk
```

(`FLET_ANDROID_SIGNING_KEY_STORE` and `FLET_ANDROID_SIGNING_KEY_ALIAS` work too, so the path stays out of the project.)

Rules for the key:

- **Never in the project.** Not in `src/` (it would be packaged **into** the app, 1.2), and not in git. This module's `.gitignore` refuses `*.jks` and `*.keystore`.
- **Back it up** somewhere safe, with its passwords. Lose it, and you can never update your app again: users would have to uninstall (losing their data) and install a "new" app.
- On Google Play, this is your **upload key**. Play re-signs the app with its own key (*Play App Signing*), so a lost upload key can be replaced by asking Google. A key for an app you hand out yourself can't be replaced.

`apksigner verify --print-certs app.apk` (in `~/Android/sdk/build-tools/<version>/`, with `JAVA_HOME` set) shows which key signed an APK.

### 1.8 Permissions, iOS and desktop builds

**Permissions.** A built app must **declare** every permission it may ask for, or the phone won't even show the prompt (Module 16, 1.4). Flet has bundles for the common ones:

```toml
[tool.flet]
permissions = ["location", "camera"]       # also: microphone, photo_library

[tool.flet.android.permission]            # anything else, by its Android name
"android.permission.VIBRATE" = true
```

Declare only what you use: users read the list, and stores ask why.

**Plain `http://`** (Module 12): Android blocks unencrypted HTTP in built apps. Use `https://` for anything real. For a test server on your own network you can allow it with `[tool.flet.android.manifest_application] usesCleartextTraffic = "true"`, and remove it again before a release.

**Deep links** (Module 09): `[tool.flet.deep_linking] scheme = "habits"` makes a link like `habits://app/week` open the app with `page.route` set to `/week`.

**iOS** needs a Mac with **Xcode** (15 or later) and CocoaPods. `flet build ios-simulator` builds for the iPhone simulator with no account. A real iPhone or the App Store needs an **Apple Developer** account (paid), a team id and a provisioning profile in `[tool.flet.ios]`. See [Flet: Packaging an app for iOS](https://flet.dev/docs/publish/ios/).

**Desktop:** `flet build macos`, `windows` and `linux` each run **on** that system (a Mac builds the Mac app, and so on). Windows needs Visual Studio with *Desktop development with C++*; macOS needs Xcode. `flet pack main.py` is an older, simpler route for desktop apps (PyInstaller, no Flutter).

Which computer can build what:

| Build on      | Android | iOS | macOS | Windows | Linux | Web |
| ------------- | :-----: | :-: | :---: | :-----: | :---: | :-: |
| macOS         | ✓       | ✓   | ✓     |         |       | ✓   |
| Windows       | ✓       |     |       | ✓       | ✓ (WSL) | ✓ |
| Linux         | ✓       |     |       |         | ✓     | ✓   |

### 1.9 Release hygiene: when it breaks on someone else's phone

On your computer, a crash prints a traceback in the terminal. On a user's phone, the app shows a red *Error running app* screen, or simply closes, and they tell you "it crashed". You need the app to **keep its own evidence**. [`release.py`](examples/03_release_ready/src/release.py) (Example 03) is a small module you copy into any app:

```python
from release import AboutButton, data_dir, setup_logging

DATA = data_dir(fallback=Path(__file__).resolve().parent / ".flet" / "storage" / "data")
LOG_FILE = setup_logging(DATA)                     # data/app.log, at most 3 × 256 KB
...
ft.AppBar(title=ft.Text("Habits"), actions=[AboutButton("Habits", DATA, LOG_FILE)])
```

| What                     | Why                                                                     |
| ------------------------ | ----------------------------------------------------------------------- |
| **A log file** in the data folder (`RotatingFileHandler`) | Stock changes, start-ups, and Flet's *Unhandled error in 'on_click' handler* with its traceback. It survives the crash and the restart. Kept small |
| **An About sheet**       | Name, version **and build number** (from the build), platform, where the data is, the end of the log |
| **"Copy details"**       | Everything above on the clipboard, ready to paste into a bug report: no more "which version do you have?" |
| **A can't-start screen** | If the database can't be opened, say so (`cannot_start()` in Example 04) instead of a red error with a traceback |

And a checklist for every release:

- [ ] Nothing talks to `localhost`, `127.0.0.1` or `0.0.0.0`; every real URL is `https://`
- [ ] The defaults are right with **no** environment variables (a phone has none to set): SQLite, in the data folder
- [ ] `ft.SafeArea` around the content: a phone draws the status bar and the camera notch **over** your app
- [ ] The window size only on the desktop (`page.window.width` means nothing on a phone); `ThemeMode.SYSTEM` follows the phone
- [ ] Save as you go. A built app is killed at once when it closes: `atexit` and "save on exit" never run
- [ ] Version and build number raised; `flet==` pinned to the version you tested
- [ ] Tested **on a phone or the emulator**, not only with `flet run`: the toolchain, the packaging and the screen size all differ

`release_check.py` (the exercise) checks the first and sixth items, and more, before you build.

One more surprise: a traceback on the phone shows the paths of the computer that **built** the app (`/Users/you/dev/.../src/main.py`), because that's where `main.pyc` was compiled. The line numbers are right; the folder is just a label.

### 1.10 New tools in this module

| Tool                                                                      | What it's for                                                        |
| ------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `flet create`                                                             | A new project with the right layout and `pyproject.toml`            |
| `flet build apk / aab / ipa / ios-simulator / macos / windows / linux / web` | Build a standalone app                                            |
| `--build-number`, `--build-version`, `--split-per-abi`, `-o`, `--exclude` | Build options (each has a `pyproject.toml` key)                      |
| `flet publish`, `flet serve`, `--no-cdn`, `--base-url`                    | A static website, and a local server to try it                       |
| `flet clean`                                                              | Delete `build/` (about 2 GB)                                         |
| `flet emulators`, `flet devices`; `avdmanager`, `emulator -avd`          | List emulators and connected phones; make and start an emulator      |
| `adb devices / install -r / uninstall / logcat -s flet.python`           | Install and watch an Android app                                     |
| `keytool -genkey`, `apksigner verify --print-certs`                       | Make a signing key; see who signed an APK                            |
| `[tool.flet]` `org`, `product`, `build_number`, `permissions`; `[tool.flet.app] path`; `[tool.flet.splash]`; `[tool.flet.android.signing]` | Build settings |
| `page.get_package_info()`                                                 | The app's own version, build number and bundle id                    |
| `FLET_APP_STORAGE_DATA`, `FLET_APP_CONSOLE`                               | The data folder; where `print()` goes in a built app                 |
| `logging.handlers.RotatingFileHandler`                                    | A log file that can't fill the phone                                 |

---

## 2. The examples

Each example is a **project** (its own `pyproject.toml` and `src/`), because that's what `flet build` builds. Run the commands from the example's folder.

| #   | Project                                                        | Topic                                                                      |
| --- | -------------------------------------------------------------- | -------------------------------------------------------------------------- |
| 01  | [`examples/01_where_am_i/`](examples/01_where_am_i/)           | One app, run five ways: where Python runs, where files and `print()` go    |
| 02  | [`examples/02_keep_it/`](examples/02_keep_it/)                 | A note kept in memory, a file and preferences: what survives a restart, a reload, an install |
| 03  | [`examples/03_release_ready/`](examples/03_release_ready/)     | `release.py`: a log file, an About sheet, a crash on purpose               |
| 04  | [`examples/04_inventory_app/`](examples/04_inventory_app/)     | **The practical:** the inventory manager as a standalone Android app       |
| —   | [`tools/make_icon.py`](tools/make_icon.py)                     | Draw `icon.png` and `splash.png`                                           |

Every example runs with `flet run src/main.py` too: you don't need the Android tools to start.

---

### Example 01: Where Am I?

```bash
cd examples/01_where_am_i
flet run src/main.py                    # 1. desktop
flet run --web src/main.py              # 2. browser, Python on your computer
flet publish src/main.py                # 3. static website: Python in the browser
flet serve dist
flet build apk                          # 4. Android
adb install -r build/apk/where-am-i.apk
```

- Run it as a desktop app and as a website (3). Compare `sys.platform`, "Python" and "This app (from the build)". Why does only one of them know the app's version?
- Close and reopen each one. Which ones count the launches, and which start at 1 every time?
- Tap **Print a line**, then **Show console.log**. Where did the line go in each case? On Android, run `adb logcat -s flet.python` and tap again.
- On the phone, "This file" says `main.pyc`. What does that tell you about what's in the app?
- Run `python exercise/release_check.py examples/01_where_am_i` from the module folder (once you've done Part A). Why does it warn about line 11, and is it right?

### Example 02: Keep It

- Save a note in the desktop app, close it, and open it again. Which of the three cards are empty?
- Publish it (`flet publish src/main.py && flet serve dist`), save a note, and **reload** the page. Which note is lost, and why only that one?
- On Android: save, close the app (swipe it away), reopen. Then `adb uninstall edu.example.keep_it` and install again. What's left now?
- `main()` reads the preference **before** the first render, and passes it in. What would the screen show for a moment if the component read it in a `use_effect`?

### Example 03: Release Ready

- Tap **Log a line** a few times, then (i) ▸ **Show log**. Find the file in the data folder on your computer.
- Tap **Crash on purpose**. Close the app, start it again, and open the log. Find *Unhandled error in 'on_click' handler* and the `ZeroDivisionError`. Who wrote that line: your code or Flet?
- Tap **Copy details** and paste it into a text file. What else would you want in a bug report?
- Build it and open About on the phone: version 1.2.0 (build 7), from `pyproject.toml`. Change `build_number`, rebuild, reinstall, and look again.
- `setup_logging()` sets Flet's own loggers to WARNING. Delete that loop and run the app: how many lines does one tap now write?

### Example 04: The practical, the inventory manager as an app

The inventory manager from Modules 15 and 18, in a project that builds. What changed from Module 18:

- `src/main.py` (the composition root) adds `setup_logging()`, the About button and `cannot_start()`, and follows the phone's light or dark mode.
- `inventory/ui/context.py` and `screens.py`: an `ActionsContext`, so `main.py` can put the About button into the list screen's app bar without the screens importing `release.py`.
- `pyproject.toml`: version, build number, splash colours, and the signing section (commented out).
- `tests/test_release.py`: 8 tests. The project is release-ready (version format, `flet` pinned, the icon is 1024 square), a fresh install starts with the sample items in SQLite, stock changes reach the log, and a broken setting gets the can't-start screen.

```bash
cd examples/04_inventory_app
python -m pytest                        # 8 passed: tests/ is next to src/, so it isn't packaged
flet run src/main.py
flet build apk
adb install -r build/apk/inventory.apk
```

- On the phone: issue 2 Arduinos, then open About ▸ **Show log**. Find the line for it: `issue ELC-101 -2 -> 6`. (The lines above it are the sample data being added on the first start.)
- Close the app and open it again. Is the stock still 6? Where is `inventory.db` (About tells you)?
- Switch the phone (or emulator) to dark mode: Settings ▸ Display. Does the app follow?
- Run `INVENTORY_STORAGE=cloud flet run src/main.py`. What do you see instead of a crash, and what's in the log?
- Make yourself a keystore (1.7), build with it, and `adb install -r` over the debug-signed app you installed first. Read the error. Then uninstall, install the signed one, raise `build_number`, build again with the **same** key, and install over it. What happens to the stock you changed?

---

## 3. Common mistakes

| Symptom                                                          | Cause                                                              | Fix                                                                     |
| ---------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| `main.py not found in the root of Flet app directory`            | The code is in `src/`, but the build looks in the project folder   | `[tool.flet.app] path = "src"`                                          |
| `ModuleNotFoundError` in the built app, fine with `flet run`     | The module isn't in `src/`, or a package isn't in `[project] dependencies` | Put your code in `src/`; list every package the app imports      |
| The icon is Flet's logo                                          | No `src/assets/icon.png` (or it's in the wrong `assets/`)          | `src/assets/icon.png`, 1024 square                                      |
| The content is under the status bar or the camera notch          | No `SafeArea`                                                      | `ft.SafeArea(content=...)` around the screen                            |
| Data saved in the website is gone after a reload                 | Pyodide's files live in memory                                     | `SharedPreferences`, or a server; or ship an app                        |
| The app on the phone can't reach your server                     | `localhost` / `127.0.0.1` is the phone itself; or plain `http://` is blocked | Your computer's address on the same Wi-Fi for tests; `https://` for real |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE: signatures do not match`    | The installed app was signed with a different key (often: debug vs release) | Sign every release with the same key; for testing, `adb uninstall` first (loses the data) |
| `INSTALL_FAILED_VERSION_DOWNGRADE`                               | The new build number is smaller than the installed one             | Raise `build_number`                                                    |
| The store refuses the upload: "version code already used"        | Same build number as an earlier upload                             | +1 for every build you hand out                                          |
| A traceback on the phone shows your computer's folders           | `main.pyc` was compiled on your computer                           | Nothing to fix: read the line numbers                                    |
| Your keystore, test database or `.env` is inside the app         | It's in `src/`, and everything in `src/` is packaged (except hidden files) | Keep keys outside the project; `exclude` what the app doesn't need |
| A folder full of your files vanished after a build               | `-o` / `--output` pointed at it: the build deletes the output folder first | Build into `build/` (the default), or an empty folder             |
| `flet emulators create` says "Created", but no emulator appears  | It couldn't create it, and said so only quietly                      | Android Studio's Device Manager, or `avdmanager create avd` (1.6)       |
| `keytool` or `apksigner`: "Unable to locate a Java Runtime"      | The JDK that Flet downloaded isn't on your `PATH`                  | `export JAVA_HOME=~/java/<version>/Contents/Home` (macOS), or use the full path |
| The disk is full                                                 | The toolchain (about 13 GB) plus about 2 GB of `build/` per project | `flet clean` in old projects; delete unused emulators                  |
| "Unable to locate a Java Runtime" in the build output, then the build goes on | macOS's placeholder `java` answered a check first | Nothing, if the build finishes                                           |
| The permission prompt never appears in the built app             | The permission isn't declared                                       | `[tool.flet] permissions = [...]` (1.8)                                 |
| "Save on exit" never saved anything                              | A built app is killed at once: `atexit` doesn't run                 | Save when the data changes                                              |

---

## 4. Exercise: Ship it

**Goal:** turn the habit tracker you finished in Module 14 into an app people can install, and ship it twice: a first release, and an update that keeps everyone's habits. First, write the tool that checks a project before every build.

```text
exercise/
├── release_check.py      Part A: the pre-build checker (A1-A9), and its self-test
└── habits/               Part B: the habit tracker, ready to become an app
    ├── pyproject.toml    B1: mostly TODOs
    └── src/
        ├── main.py       the Module 14 habit tracker (B3: two TODOs)
        └── release.py    the same release.py as the examples
```

### Part A: `release_check.py`

A build takes minutes. Finding out **after** it that the version is `"1.0"`, the icon is missing, or the app still talks to `127.0.0.1` wastes them. Some mistakes (a keystore packaged **into** the app) are worse than slow. `release_check.py` checks a project in a second:

```text
$ python exercise/release_check.py exercise/habits
  ERROR    version: Use major.minor.patch, like 1.0.0
  ERROR    Add flet to [project] dependencies
  ERROR    No main.py: flet build has nothing to start
  warning  No build_number: every build will be build 1
  warning  No product name: the icon will say habits
  warning  No org: the bundle id will start with com.flet
  warning  No assets/icon.png or icon.svg: the app gets Flet's logo

3 error(s): fix them before you build.
```

Write the nine functions it needs. Each one's docstring says exactly what to return. No Flet, no screen:

| #  | Function                      | Does                                                                         |
| -- | ----------------------------- | ---------------------------------------------------------------------------- |
| A1 | `parse_version(text)`         | `"1.4.2"` → `(1, 4, 2)`; anything else is a `ValueError`                    |
| A2 | `bump_version(version, part)` | `patch` / `minor` / `major`, resetting the parts to the right               |
| A3 | `bundle_id(org, name)`        | `"edu.example"`, `"Habit Tracker!"` → `"edu.example.habit_tracker"`          |
| A4 | `bundle_id_problems(bid)`     | Why Android would refuse an id: empty parts, digits first, `-`, Java keywords |
| A5 | `png_size(data)`              | Width and height from a PNG's header (8 bytes of signature, then `>II` at 16) |
| A6 | `icon_problems(assets)`       | No icon, not a PNG, not square, too small                                    |
| A7 | `dev_urls(source)`            | Lines that mention `localhost`, `127.0.0.1` or `0.0.0.0`                     |
| A8 | `check_project(folder)`       | Every problem, errors first, using A1-A7 and `packaged_files()`              |
| A9 | `next_release(text, part)`    | The same `pyproject.toml` text, version bumped and `build_number` + 1, comments kept |

```bash
python exercise/release_check.py --test          # all 10 checks must PASS
```

Then the command line works: the report, and `--bump patch` (A9), which you'll use in B5.

### Part B: Ship the habit tracker

`habits/src/main.py` is the course's finished Module 14 habit tracker. If you finished your own, you may use it instead (keep the name `main.py`).

**B1. `pyproject.toml`.** Fill in every TODO: version `1.0.0`, a description, `flet` pinned, your `org` (`edu.<school>.<you>`), a `product` name, `build_number = 1`, and the app path. Run `release_check.py` until the errors are gone.

**B2. Icon and splash.** Draw them with `tools/make_icon.py` (or draw your own: 1024 square, transparent). Add the splash colours to `pyproject.toml`. Run `release_check.py` until it says **Ready to build**.

**B3. Make it supportable.** Wire in `release.py` at the two `# TODO B3` lines: log to `DATA_DIR / "app.log"` from `main()`, log one line when the app starts, and put the About button in the app bar. Run `flet run src/main.py`, add a habit, and check About ▸ Show log.

**B4. Build it, twice over.**

1. **Web:** `flet publish src/main.py` and `flet serve dist`. Add a habit, tick a day, then **reload** the page.
2. **Android:** make your keystore (1.7, outside the project), and build `flet build apk` signed with it. Install it on a phone or the emulator. Add three habits and tick a few days. Open About.

**B5. Ship an update.** Users found nothing wrong, but you want to change something small: a different seed colour, say. Make the change, then:

```bash
python ../release_check.py . --bump patch      # 1.0.0 → 1.0.1, build 1 → 2
flet build apk                                 # the same key
adb install -r build/apk/habits.apk            # over the old one, NOT uninstall first
```

Open the app. The habits and ticks from B4 must still be there, and About must say **1.0.1 (build 2)**.

> Can't install the Android tools (about 15 GB)? Do B4 with `flet build web` or `flet publish` only, and ask your instructor about B5.

### What to submit

1. The `exercise/` folder: `release_check.py` and `habits/`, **without** `build/`, `dist/` or your keystore
2. The output of `python exercise/release_check.py --test` (10/10) and of `python exercise/release_check.py exercise/habits` (Ready to build)
3. Screenshots:
   - the published website **after** the reload (B4.1);
   - the app's icon on the phone's home screen or app list;
   - About on the phone after B4 (1.0.0, build 1) and after B5 (1.0.1, build 2), with your habits still behind it
4. Short answers:
   - **a.** What happened to your habits after the reload in B4.1, and why? If the habit tracker had to work as a website, what would you change?
   - **b.** What is your app's bundle id? What would happen to your users' habits if you changed `org` for version 1.0.2?
   - **c.** Where is your keystore, and who else has a copy? What happens if you lose it?
   - **d.** A user says "the app crashed when I deleted a habit". What do you ask them to send, and where will you look first?

### Grading checklist

- [ ] `release_check.py --test`: 10/10
- [ ] `release_check.py exercise/habits`: Ready to build, no warnings you can't explain
- [ ] `pyproject.toml`: semantic version, `flet` pinned, your own `org`, product, build number, splash colours
- [ ] An icon that's readable at 48 pixels
- [ ] The log file and the About sheet work in the built app
- [ ] The update kept the data, and shows the new version and build number
- [ ] No keystore, password, `build/` or `dist/` in what you submit
- [ ] Written answers

**Stretch (optional):**
- **A different key:** build version 1.0.2 with the **debug** key (no signing settings) and try to install it over your release. Read the error, and explain it in one sentence.
- **Play-ready:** `flet build aab`. How big is it compared with the APK, and why can it be smaller for each phone?
- **Smaller:** add `[tool.flet.android] split_per_abi = true`. Which of the APKs does your phone need?
- **More checks:** add a check to `check_project` that warns about `print(` in the app's code, or about a `permissions` entry the code never uses.
- **CI:** a GitHub Actions workflow that runs `release_check.py` and the tests on every push (Module 18, 1.13), and fails if the project isn't ready to build.

---

## 5. Review questions

1. Where does your Python code run with `flet run`, `flet run --web`, `flet publish` and `flet build apk`? Name one thing that changes for each.
2. What goes into a built app, and what doesn't? Why should a signing key never be in `src/`?
3. What is a bundle id, how does `flet build` make it, and why must it never change after the first release?
4. What do the version and the build number each mean, and who reads which? What happens if you install build 3 over build 4?
5. How does a built app know its own version? Why shouldn't the version also be typed in your code?
6. What are the rules for a good icon? What does `flet build` do with `icon.png`?
7. What's the difference between `flet publish` and `flet build web`? What does `--no-cdn` change?
8. In a published website, which survives a reload: a file in the data folder, a SQLite database, a `SharedPreferences` value? Why?
9. What does the first `flet build apk` download, and roughly how much space does the toolchain need?
10. What do `adb install -r`, `adb uninstall` and `adb logcat -s flet.python` do?
11. When would you build an APK, a split APK, or an AAB?
12. Why must every update be signed with the same key? What's the difference between the debug key and an upload key?
13. Where should a keystore and its passwords be kept, and where never?
14. Why does a built app need to declare permissions? What happens if it doesn't?
15. What does an iOS build need that an Android build doesn't?
16. On a user's phone there's no terminal. Name three things that make the app supportable anyway.
17. Why does a traceback from the phone show your computer's folders?
18. Why test on a phone or emulator before a release, when `flet run` works?

---

## 6. Key terms

| Term                       | Meaning                                                                                       |
| -------------------------- | --------------------------------------------------------------------------------------------- |
| **Build**                  | Turning your project into an app a user can install or open                                   |
| **Standalone app**         | An app that carries its own Python, with no `flet run` or server                              |
| **Target platform**        | What a build is for: Android, iOS, macOS, Windows, Linux, the web                            |
| **Toolchain**              | The tools a build needs: Flutter, a JDK, the Android SDK, Xcode...                           |
| **App folder**             | The folder that's packaged into the app (`[tool.flet.app] path`, usually `src/`)              |
| **Bundle id / application id** | The app's identity on the phone and in the store: `edu.example.inventory`                |
| **Asset**                  | A file the app uses at run time: icons, images, fonts                                         |
| **Splash screen**          | The picture shown while the app starts                                                        |
| **Semantic version**       | `major.minor.patch`: what changed, for people                                                 |
| **Build number** (versionCode) | A whole number that grows with every build: which is newer, for the phone and the store  |
| **Pyodide**                | Python compiled to WebAssembly, so it runs inside a browser                                   |
| **Static website**         | Files a web host serves as they are, with no program running on the server                    |
| **CDN**                    | A network of servers that delivers common files (Pyodide, fonts) quickly from nearby          |
| **APK**                    | An Android app file you can install directly                                                  |
| **AAB** (App Bundle)       | The file you upload to Google Play; Play makes each phone's APK from it                      |
| **ABI**                    | A kind of phone CPU (`arm64-v8a`, `armeabi-v7a`, `x86_64`)                                    |
| **adb**                    | The Android Debug Bridge: install, remove and watch apps from your computer                   |
| **Emulator**               | A pretend phone that runs on your computer                                                    |
| **logcat**                 | The phone's log, read with `adb logcat`                                                       |
| **Signing**                | Adding a signature that proves who built the app                                              |
| **Keystore**               | A password-protected file that holds signing keys                                             |
| **Debug key**              | The key a build uses when you configure none: fine for testing, not for release              |
| **Upload key**             | Your key for signing what you upload to a store                                               |
| **Permission (declared)**  | A permission listed in the app, so it's allowed to ask the user for it                        |
| **Provisioning profile**   | Apple's file that says which devices and accounts may run an iOS app                          |
| **Release hygiene**        | What makes an app supportable after it leaves your computer: logs, About, safe defaults       |

---

## 7. Completion checklist

- [ ] Ran Example 01 as a desktop app, a website and (if you can) an Android app, and compared the screens
- [ ] Lost the file note, but not the preference, in the published Example 02
- [ ] Crashed Example 03 on purpose and found the traceback in its log after a restart
- [ ] Ran the practical's tests, built it, and issued stock on a phone or the emulator
- [ ] Read the "signatures do not match" error with your own eyes
- [ ] Made a keystore, stored it outside the project, and backed it up
- [ ] Exercise submitted

**Next:** [Module 20: Capstone project](../T20-Capstone-Project/). You can now build an app, test it, and ship it. Next: design and ship a complete mobile application of your own, from the first sketch to an installable release.

## References

- [Flet: Publishing a Flet app](https://flet.dev/docs/publish/)
- [Flet: Packaging an app for Android](https://flet.dev/docs/publish/android/)
- [Flet: Packaging an app for iOS](https://flet.dev/docs/publish/ios/)
- [Flet: Static website](https://flet.dev/docs/publish/web/static-website/)
- [Flet: Dynamic website](https://flet.dev/docs/publish/web/dynamic-website/)
- [Flet: macOS](https://flet.dev/docs/publish/macos/), [Windows](https://flet.dev/docs/publish/windows/), [Linux](https://flet.dev/docs/publish/linux/)
- [Flet CLI: flet build](https://flet.dev/docs/cli/flet-build/)
- [Flet CLI: flet publish](https://flet.dev/docs/cli/flet-publish/)
- [Flet CLI: flet emulators](https://flet.dev/docs/cli/flet-emulators/)
- [Flet CLI: flet pack](https://flet.dev/docs/cli/flet-pack/)
- [Android: Android Debug Bridge (adb)](https://developer.android.com/tools/adb)
- [Android: Create and manage virtual devices](https://developer.android.com/studio/run/managing-avds)
- [Android: Sign your app](https://developer.android.com/studio/publish/app-signing)
- [Android: Version your app](https://developer.android.com/studio/publish/versioning)
- [Android: About Android App Bundles](https://developer.android.com/guide/app-bundle)
- [Semantic Versioning](https://semver.org/)
- [Pyodide: Dealing with the file system](https://pyodide.org/en/stable/usage/file-system.html)
- [Python: logging.handlers (RotatingFileHandler)](https://docs.python.org/3/library/logging.handlers.html)
- [Apple Developer Program](https://developer.apple.com/programs/)
