<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: true
id: T00-Installation-and-Environment
name: T00-Installation-and-Environment
title: Installation and Environment
description: Install Flet, run Python apps on desktop, web and a phone, and build
  "Hello Mobile".
category: Assignments
date_due:
  month: 1
  day: 25
  year: 2027
  hour: 2359
```

</details>

# Module 00: Installation and Environment

<center><img src="./images/progress-00.svg" width="600"></center>

**Practical application:** Hello Mobile

> **Time:** 60–90 minutes
> **You need:** basic Python (functions, variables, f-strings), a terminal, and a laptop. A phone helps but is optional; a browser works as a stand-in.

---

## Learning objectives

By the end of this module you can:

1. Explain what Flet is and how a Python program ends up drawing a screen on a phone.
2. Create a virtual environment and install Flet in it.
3. Run a Flet app three ways: in a desktop window, in a browser, and on a phone.
4. Use hot reload to see code changes without restarting.
5. Use a diagnostic app to find out which Python, which Flet, and which platform you are on.

---

## 1. Background

### 1.1 What is Flet?

[Flet](https://flet.dev) lets you build graphical apps (desktop, web and mobile) **entirely in Python**. You never write HTML, CSS, JavaScript, Dart, Swift or Kotlin.

Underneath, Flet uses Google's [Flutter](https://flutter.dev), the toolkit behind many popular Android and iOS apps. Flutter draws the buttons, text and lists. Flet hands those Flutter widgets to you as Python objects called **controls**.

### 1.2 How it works: two halves

A Flet app has two parts that talk to each other:

```mermaid
flowchart LR
    subgraph Computer["Your computer"]
        P["Python process<br/>(your code: main(page))"]
    end
    subgraph Client["Client (where you see the app)"]
        D["Desktop window"]
        W["Browser tab"]
        M["Phone: Flet app"]
    end
    P <-->|"control changes →<br/>← clicks, typing"| D
    P <-->|same protocol| W
    P <-->|"same protocol<br/>(over Wi-Fi)"| M
```

- **The Python side** runs your code. It decides what is on the screen and responds to events.
- **The client** draws the screen and sends back user actions such as taps and typing.

When you call `page.update()`, Flet works out what changed and sends only that to the client. When the user taps a button, the client tells Python, and Python runs your function.

**Why this matters during development:** when you test on your phone in this module, the Python code still runs **on your laptop**. The phone only displays the result. That is why both must be on the same network, and why editing a file on your laptop immediately changes what the phone shows.

Later, in Module 19, you will **package** the app so the Python runs on the phone itself, with no laptop needed. That is a different setup with more tools, so we leave it for later.

### 1.3 Ways to run an app

| Mode             | Command                                | Good for                               | Does **not** prove                |
| ---------------- | -------------------------------------- | -------------------------------------- | --------------------------------- |
| Desktop window   | `flet run app.py`                      | Fast everyday development              | Behaviour on a real phone         |
| Browser          | `flet run --web app.py`                | Testing web, trying screen sizes       | Native mobile behaviour           |
| Phone (Flet app) | `flet run --android app.py` / `--ios`  | Real touch, real keyboard, real screen | That it works without your laptop |
| Packaged app     | `flet build apk` / `ipa` *(Module 19)* | Shipping to users                      | (this is the real thing)          |

In this course you will mostly develop on the **desktop**, check on the **phone** often, and **package** at the end.

---

## 2. Install your tools

### 2.1 What you need

| Tool                                  | Why                      | Notes                                                                               |
| ------------------------------------- | ------------------------ | ----------------------------------------------------------------------------------- |
| **Python 3.10+**                      | Flet needs 3.10 or newer | 3.12 or 3.13 recommended. [python.org/downloads](https://www.python.org/downloads/) |
| **VS Code**                           | Editor                   | Plus the Microsoft **Python** extension                                             |
| **Flet app on your phone** (optional) | Run your code on a phone | Search "Flet" in the Google Play Store or Apple App Store                           |

You do **not** need Android Studio, Xcode, Flutter or Java for this module. Those come in Module 19.

Check your Python:

```bash
# macOS / Linux
python3 --version

# Windows
py --version
```

If you see `Python 3.10` or higher, continue.

### 2.2 Create a virtual environment

A **virtual environment** (venv) is a private folder of packages for one project. It keeps this course's Flet version separate from everything else on your machine. **Every module in this course assumes you have activated a venv.**

Open this module's folder in VS Code (*File → Open Folder…*), then open the terminal (*View → Terminal*).

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> If PowerShell refuses to run the script, use Command Prompt and run `.venv\Scripts\activate.bat` instead.

When the venv is active, your prompt starts with `(.venv)`. **Each new terminal needs activating again.**

In VS Code, press `Ctrl+Shift+P` (or `Cmd+Shift+P`), choose **Python: Select Interpreter**, and pick the one inside `.venv`. VS Code will then activate it in new terminals for you.

### 2.3 Install Flet

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

`requirements.txt` installs `flet[all]`. The `[all]` part is an **extra**: besides the core library it brings in the `flet` command-line tool, the desktop client, and the web client.

<details>
<summary>Prefer <code>uv</code>? (optional, faster)</summary>

If you already use [uv](https://docs.astral.sh/uv/):

```bash
uv venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

Everything else in this module is the same.
</details>

### 2.4 Verify

```bash
flet --version
flet doctor
```

`flet --version` should print `1.1.x` or newer. `flet doctor` checks your setup. It may complain about missing Android or iOS **build** tools. You can ignore that until Module 19.

> ✅ **Checkpoint:** write down your Python version and Flet version. You will need them for the exercise.

---

## 3. The examples

All commands below are run **from this module's folder** with the venv active.

| #   | File                                                                   | What it shows                                        |
| --- | ---------------------------------------------------------------------- | ---------------------------------------------------- |
| 01  | [`examples/01_hello_world.py`](examples/01_hello_world.py)             | The smallest Flet app                                |
| 02  | [`examples/02_hello_mobile.py`](examples/02_hello_mobile.py)           | **Hello Mobile**: a phone-shaped app screen          |
| 03  | [`examples/03_environment_info.py`](examples/03_environment_info.py)   | Diagnostic: which Python, which Flet, which platform |
| 04  | [`examples/04_hot_reload.py`](examples/04_hot_reload.py)               | Edit, save, and see the change immediately           |
| 05  | [`examples/05_first_interaction.py`](examples/05_first_interaction.py) | A button that runs Python code                       |

---

### Example 01: Hello World

```bash
flet run examples/01_hello_world.py
```

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Hello World"
    page.add(ft.Text("Hello, World!", size=32))


if __name__ == "__main__":
    ft.run(main)
```

A window opens with the greeting. **The first launch can take a while** because Flet downloads its desktop client once.

| Line                      | What it does                                                                                          |
| ------------------------- | ----------------------------------------------------------------------------------------------------- |
| `import flet as ft`       | Import Flet under the conventional short name `ft`                                                    |
| `def main(page: ft.Page)` | Flet calls this once per session (each window, tab or phone) and gives you a `Page`, the blank screen |
| `page.title = ...`        | Sets the window or tab title                                                                          |
| `ft.Text("...", size=32)` | Creates a **control**: a piece of UI. Text is the simplest one                                        |
| `page.add(...)`           | Puts controls on the page and shows them                                                              |
| `ft.run(main)`            | Starts Flet and tells it which function builds the UI                                                 |

Every Flet app in this course follows the same pattern: **write a `main(page)`, add controls to the page, and call `ft.run(main)`.**

> **`flet run` vs `python`:** both work. `python examples/01_hello_world.py` runs the app once. `flet run examples/01_hello_world.py` also **watches the file and reloads when you save** (see Example 04). Use `flet run` while developing.

**Try it in a browser:**

```bash
flet run --web examples/01_hello_world.py
```

A browser tab opens with the same app. The code did not change; only the client did. Stop the app with `Ctrl+C` in the terminal.

---

### Example 02: Hello Mobile

```bash
flet run examples/02_hello_mobile.py
```

This is the module's practical application: a screen that looks like a mobile app, with an app bar, an icon, and centred text.

Key ideas:

**A phone-sized window on desktop.** Most of your development happens on a laptop, but you are building phone apps. Making the window phone-sized lets you see roughly what a phone will show:

```python
if not page.web and page.platform in (
    ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX,
):
    page.window.width = 393
    page.window.height = 852
```

`page.window` controls the **desktop window**. On a phone or in a browser there is no window to resize, so we only set it on desktop. The `if` makes that clear to the reader, even though Flet would ignore it anyway. 393 × 852 is a common modern phone size in *logical pixels* (the size the app sees, not the raw screen resolution).

**Centring content:**

```python
page.vertical_alignment = ft.MainAxisAlignment.CENTER
page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
```

The page stacks controls top to bottom. These two lines centre that stack. Module 03 explains *main axis* and *cross axis* properly.

**An app bar:**

```python
page.appbar = ft.AppBar(title=ft.Text("Hello Mobile"), bgcolor=ft.Colors.INDIGO, ...)
```

The app bar is not added with `page.add()`. It has its own slot on the page (`page.appbar`) because it always stays at the top.

**Colours and icons** come from `ft.Colors` and `ft.Icons`, which contain thousands of named values. Browse the icons at <https://flet.dev/docs/reference/icons>.

**Try it on your phone** (see [Section 4](#4-run-on-a-real-phone)):

```bash
flet run --android examples/02_hello_mobile.py   # or --ios
```

---

### Example 03: Environment Info

```bash
flet run examples/03_environment_info.py
```

A diagnostic screen in two halves:

- **Python side:** Python version, the *path* of the interpreter, whether a venv is active, Flet version, and computer OS.
- **Client side:** the platform the UI is drawn on, whether it is a browser, and the current screen size.

Run it on desktop, then with `--web`, then on your phone, and compare. You will see the **Python side stay the same** (it is always your laptop) while the **client side changes**. That is the architecture from Section 1.2, made visible.

Things worth noticing in the code:

```python
in_venv = sys.prefix != sys.base_prefix
```

This is the standard way to check for a virtual environment. If it says **NOT active**, you installed or ran with the wrong Python. That causes most "No module named flet" errors.

```python
def on_resize(e: ft.PageResizeEvent):
    show_size(e.width, e.height)
    page.update()

page.on_resize = on_resize
```

Resize the window (or rotate your phone) and the size updates. This is your first **event handler**: a function Flet calls when something happens. Note `page.update()`. Changing `size_text.value` changes the Python object, and `update()` sends that change to the screen. (Flet 1.x also does this automatically when a handler finishes. Module 01 explains both, and Module 04 covers events in depth.)

The program also `print()`s to the terminal, so if the window fails to appear you still get the facts.

> 💡 Keep this file. Whenever something breaks later in the course, run it first.

---

### Example 04: Hot Reload

```bash
flet run examples/04_hot_reload.py
```

1. Put the app window next to your editor.
2. Change a line marked `# <-- EDIT ME`, for example `COLOR = ft.Colors.ORANGE`.
3. Save. The window updates within a second or two.
4. Uncomment the `page.add(ft.Text("I was added by hot reload!"))` line and save.

Hot reload is the main reason to use `flet run` rather than `python`. It also works when the app is on your phone: save on your laptop, and the phone updates.

**Caveat:** hot reload **re-runs `main()` from the beginning**. Anything the user typed or clicked is lost on each reload. That is normal.

If you make a typo, the terminal shows a Python error and the app stops updating. Fix the typo and save again.

---

### Example 05: First Interaction

```bash
flet run examples/05_first_interaction.py
```

```python
name_field = ft.TextField(label="Your name", autofocus=True)
greeting = ft.Text(size=24)

def say_hello(e):
    name = name_field.value.strip() or "stranger"
    greeting.value = f"Hello, {name}! 👋"
    page.update()

page.add(..., name_field, ft.Button("Say hello", on_click=say_hello), greeting)
```

Type a name and tap **Say hello**.

This is a preview of later modules, included here as an **end-to-end test of your setup**. Run it on your phone: you type with the phone's keyboard, the phone sends the tap to Python **on your laptop**, `say_hello` runs there, and the new text travels back to the phone. If this works, every part of your environment works.

You don't need to understand every line yet. Modules 01, 02 and 04 explain controls, `.value` and `on_click` in detail.

---

## 4. Run on a real phone

1. Install the **Flet** app from the Google Play Store (Android) or the Apple App Store (iPhone/iPad). See [Testing on mobile](https://flet.dev/docs/getting-started/testing-on-mobile/).
2. Put your phone and laptop on the **same Wi-Fi network**.
3. Run one of:

   ```bash
   flet run --android examples/02_hello_mobile.py
   flet run --ios examples/02_hello_mobile.py
   ```

4. The terminal shows a **QR code** and a URL. Scan the QR code with your phone to open it in the Flet app, or open the Flet app and type in the URL by hand.
5. If the phone asks for permission to access the **local network**, allow it.
6. Edit the file on your laptop and save. The phone updates.

> **Campus Wi-Fi often blocks devices from seeing each other** ("client isolation"). If the phone cannot connect, try your phone's **personal hotspot** with the laptop joined to it. If that is not possible either, use the browser method below. It is fine for this module.

### No phone? Pretend with the browser

```bash
flet run --web examples/02_hello_mobile.py
```

In Chrome or Edge, open DevTools (`F12` or `Cmd+Option+I`), click the **device toolbar** icon (`Ctrl+Shift+M` / `Cmd+Shift+M`), and choose a phone or type a size:

| Profile       | Width × height (logical px) |
| ------------- | --------------------------- |
| Small phone   | 360 × 640                   |
| Typical phone | 393 × 852                   |
| Large phone   | 440 × 956                   |
| Tablet        | 768 × 1024                  |

Run Example 03 this way and watch the reported screen size change as you pick devices.

---

## 5. Troubleshooting

| Symptom                                          | Likely cause → fix                                                                                                                             |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `python: command not found`                      | Use `python3` (macOS/Linux) or `py` (Windows) to create the venv. Once it is active, `python` works                                            |
| `No module named 'flet'`                         | Venv not active, or VS Code is using a different interpreter. Activate `.venv`, re-select the interpreter, and run Example 03 to confirm       |
| `flet: command not found`                        | Same cause: venv not active. As a fallback, `python -m flet.cli run ...` does the same thing                                                   |
| First run hangs for a long time                  | It is downloading the desktop client. Wait, and check your internet connection                                                                 |
| Window never appears                             | Try `flet run --web ...`. Run with `-v` (`flet run -v ...`) for detailed logs                                                                  |
| Saving doesn't reload                            | Are you running with `flet run` (not `python`)? Did you save the file that is actually running? Is there a syntax error in the terminal?       |
| Phone can't connect                              | Same Wi-Fi? Local-network permission allowed? Campus isolation (try hotspot)? Firewall prompt on the laptop (allow on *private* networks only) |
| Phone shows "unknown control" or a version error | The Flet app on the phone and the `flet` package on your laptop are too far apart in version. Update both                                      |

**Never** turn off your firewall or expose the development server to the internet to make things work.

---

## 6. Exercise: Hello Me

**Goal:** make Hello Mobile your own and show that your environment works on at least two targets.

Open [`exercise/hello_me.py`](exercise/hello_me.py) and complete the `TODO`s:

1. Put your name in the page title.
2. Add an `AppBar` with a colour you choose.
3. Replace the placeholder with:
   - an `Icon` that represents you or a hobby,
   - your name, large and bold,
   - one sentence about yourself,
   - your major and expected graduation year.
4. Show which platform the app is running on, e.g. `Running on: android` or `Running on: web`. *(Hint: `page.platform` and `page.web`. Look at Example 03.)*

Run it with `flet run exercise/hello_me.py` and use hot reload as you work.

### What to submit

1. Your completed `hello_me.py`.
2. **Two screenshots** of it running on different targets: desktop **plus** phone (preferred) or browser in device mode.
3. A screenshot of **Example 03** on any target, showing your Python version, Flet version and `Virtual env: active`.
4. Two or three sentences answering: *when your app ran on your phone (or browser), where was the Python code actually running, and how do you know?*

### Grading checklist

- [ ] App runs without errors
- [ ] Title, app bar, icon, name, sentence, major/year all present
- [ ] Platform label shows the correct value on each target
- [ ] Two screenshots from different targets
- [ ] Example 03 screenshot shows an active venv
- [ ] Written answer correctly describes the Python/client split

**Stretch (optional):** make the platform label show a different icon for each platform (phone icon on Android/iOS, globe on web, laptop on desktop).

---

## 7. Key terms

| Term                    | Meaning                                                                                             |
| ----------------------- | --------------------------------------------------------------------------------------------------- |
| **Control**             | A piece of UI in Flet (`Text`, `Button`, `Icon`, …)                                                 |
| **Page**                | The root of the screen. `main(page)` receives it                                                    |
| **Client**              | The program that draws the UI: a desktop window, a browser, or the Flet phone app                   |
| **Session**             | One connected client. Each one gets its own call to `main()`                                        |
| **`page.update()`**     | Sends your changes to the screen                                                                    |
| **Hot reload**          | `flet run` restarting your app automatically when you save                                          |
| **Virtual environment** | A per-project folder of Python packages                                                             |
| **Logical pixels**      | Device-independent size units. A 393-wide phone is 393 logical px regardless of its true resolution |

---

## 8. Completion checklist

- [ ] Python 3.10+ installed
- [ ] `.venv` created, activated and selected in VS Code
- [ ] `flet --version` prints 1.1 or newer
- [ ] Ran Examples 01–05 on desktop
- [ ] Ran at least one example in the browser
- [ ] Ran at least one example on a phone (or documented why not and used browser device mode)
- [ ] Used hot reload
- [ ] Exercise submitted



**Next:** [Module 01: Application anatomy](../T01-Application-Anatomy/). We take apart a Flet app piece by piece: the page, the control tree, properties, and updates.
