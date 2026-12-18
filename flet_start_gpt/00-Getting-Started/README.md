<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L00
name: L00
title: Getting Started with Flet
description: Install Flet and test a Python application on desktop, web, and mobile.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 00 — Getting Started with Flet

<center><img src="./images/progress-00.svg" width="600"></center>

> **Estimated time:** 60–90 minutes. **Prerequisites:** basic Python, terminal navigation, and access to a computer. A phone is recommended but not required for the browser fallback.

## 1. Learning objectives

By the end of this lesson, you should be able to:

- Create and activate a Python virtual environment.
- Install Flet and identify the installed version.
- Run a Python graphical application on desktop and web.
- Use browser developer tools to test different phone viewport sizes.
- Connect a physical phone to a Flet development server.
- Demonstrate hot reload and diagnose basic setup problems.

## 2. What is Flet?

![Architecture illustration](./images/architecture.svg)

Flet is an open-source Python framework for graphical applications. Its client uses Flutter to display controls such as buttons, text fields and lists. Python defines the interface and handles application behavior.

```mermaid
flowchart TD
    A[Python application logic] <--> B[Flet framework]
    B <--> C[Flutter-based client]
    C --> D[Desktop]
    C --> E[Browser]
    C --> F[Mobile device]
```

During local development, the Python process can run on your computer while the interface is displayed on your phone. A packaged mobile app is a different deployment model; we will cover packaging later.

| Mode                 | What it tests                    | What it does not prove                       |
| -------------------- | -------------------------------- | -------------------------------------------- |
| Desktop              | Basic UI and Python logic        | Mobile hardware behavior                     |
| Browser              | Web rendering and interaction    | Native mobile compatibility                  |
| Phone-sized viewport | Layout at different screen sizes | Actual phone OS behavior                     |
| Flet mobile client   | Interaction on physical hardware | Standalone installation or offline operation |
| Packaged app         | Native deployment                | Compatibility with every device              |

## 3. Optional zero-install warm-up

Visit [Flet Studio](https://studio.flet.dev/) or its [gallery](https://studio.flet.dev/gallery). Open an example, inspect its Python source, and run the preview. Change a visible text value if editing is available. Studio is optional; no paid account is required for the local course workflow. Do not place secrets in public projects.

## 4. Install the development tools

Install [Python](https://www.python.org/downloads/) (3.12 recommended; Flet documents 3.10 or later), [VS Code](https://code.visualstudio.com/), its Microsoft Python extension, and optionally Git and Chrome. On Ubuntu/Debian, install the venv package if necessary (`sudo apt install python3-venv`). Use an existing supported Python installation if available.

You do not need Android Studio, Xcode, Java, Node.js or the Flutter SDK for the initial development exercises. Native packaging has additional requirements.

Open this lesson folder in VS Code and open its integrated terminal. If working from scratch, create a directory first:

```bash
mkdir hello-flet
cd hello-flet
```

### macOS and Linux

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
```

### Windows PowerShell

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt and `.venv\Scripts\activate.bat`, or invoke `.venv\Scripts\python.exe` directly. Do not disable system-wide security policies.

### All platforms

```bash
python -m pip install --upgrade pip
python -m pip install "flet[all]"
flet --version
flet doctor
```

If using the supplied folder, `python -m pip install -r requirements.txt` is equivalent to installing the Flet dependency above. The `all` extra includes the development tooling and clients. A missing Android or iOS build tool in `flet doctor` does not necessarily prevent this lesson's basic exercises.

In VS Code, use **Python: Select Interpreter** from the command palette and choose the interpreter in `.venv`. Activate the environment again when opening a new terminal.

Record the versions and interpreter location:

```bash
python --version
python -c "import sys; print(sys.executable)"
python -m pip show flet
```

A virtual environment isolates Python packages from other projects. Never commit `.venv` to Git. This draft uses the latest stable package available at installation; the instructor will pin a tested version before course-wide distribution.

## 5. Your first application

![Hello illustration](./images/hello.svg)

Open `examples/01_hello.py` (or create it with the following code):

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Hello Flet"
    page.add(ft.Text("Hello, mobile world!", size=30))


if __name__ == "__main__":
    ft.run(main)
```

From the lesson root, run:

```bash
flet run examples/01_hello.py
```

Expect a desktop window displaying the greeting. The first launch may download a client and take longer. If you created the file elsewhere, adjust the path accordingly.

| Code                  | Meaning                                                    |
| --------------------- | ---------------------------------------------------------- |
| `import flet as ft`   | Import the library under a short alias                     |
| `main(page: ft.Page)` | Define the function Flet calls to initialize the interface |
| `page.title`          | Set the application title                                  |
| `ft.Text(...)`        | Create a text control                                      |
| `page.add(...)`       | Add the control to the page                                |
| `ft.run(main)`        | Start the application                                      |

### Hot reload experiment

Keep the command running. Change the greeting to your own name, save the file, and observe the window. Change the font size to 40 and save again. Hot reload may restart application state; do not assume data survives it. Stop the development process with Ctrl+C in the terminal.

## 6. Run in a browser

![Viewport illustration](./images/viewport.svg)

```bash
flet run --web examples/01_hello.py
```

Open the local URL printed in the terminal if the browser does not open automatically. Keep the terminal running. This is a development server, not a public deployment.

### Simulate a phone with Chrome

1. Open developer tools (macOS: Cmd+Option+I; Windows/Linux: Ctrl+Shift+I).
2. Click the device toolbar icon, or use Cmd+Shift+M / Ctrl+Shift+M while DevTools has focus.
3. Select a device or Responsive mode.
4. Enter a width and height, then try landscape orientation.
5. Repeat with at least two sizes.

| Preview profile | Logical width | Logical height |
| --------------- | ------------: | -------------: |
| Compact phone   |           360 |            640 |
| Typical phone   |           393 |            852 |
| Large phone     |           440 |            956 |
| Tablet          |           768 |           1024 |

These are representative logical dimensions, not physical pixel resolutions. Browser emulation does not reproduce all native hardware, safe areas or operating-system behavior.

### Optional desktop phone-sized window

```bash
flet run examples/03_viewport.py -- --phone-preview
```

The example sets `page.window.width` and `page.window.height` only when the preview argument is supplied. These properties size a desktop window, not the actual phone screen. Window decorations can reduce usable content space.

## 7. Test on a physical phone

![Device illustration](./images/device.svg)

Install the official Flet mobile client using the store links in [Testing on Mobile](https://flet.dev/docs/getting-started/testing-on-mobile/). Connect your phone and computer to the same trusted local network. Stop any earlier Flet process.

**Android:**

```bash
flet run --android examples/01_hello.py
```

**iPhone or iPad:**

```bash
flet run --ios examples/01_hello.py
```

Follow the terminal and mobile-client instructions to connect to the displayed development address (scan the QR code if offered). Allow local network access if prompted. Keep the development server running. Edit the greeting, save it, and verify the change on your phone.

```mermaid
flowchart LR
    A[VS Code] --> B[Python / Flet server]
    B <-->|Trusted local network| C[Flet mobile client]
```

If campus Wi-Fi isolates devices, try an authorized private network or personal hotspot. A browser preview is an acceptable fallback for this lesson if a phone is unavailable or campus networking blocks the connection. Do not disable your firewall or expose the development server to the internet.

## 8. Mini-lab: Verify interactive behavior

![Counter illustration](./images/counter.svg)

Run `examples/02_counter.py` on desktop, then on your phone or browser.

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Counter"
    count = ft.Text("0", size=40)

    def increment(e):
        count.value = str(int(count.value) + 1)
        page.update()

    page.add(count, ft.Button(content="Increment", on_click=increment))


if __name__ == "__main__":
    ft.run(main)
```

Press Increment five times. The displayed value should become 5. The button invokes a Python callback, which changes the text control. We will examine callbacks and state in later lessons.

Modify the initial value to 10 and the increment amount to 2. Restart the application and press the button three times. Expected result: 16.

## 9. Troubleshooting

| Symptom                      | What to check                                                                                    |
| ---------------------------- | ------------------------------------------------------------------------------------------------ |
| `python` not found           | Install Python; reopen the terminal; try `python3` or `py` before activation                     |
| `No module named flet`       | Activate `.venv`; select the correct VS Code interpreter; reinstall in that environment          |
| `flet` not found             | Verify environment activation and `python -m pip show flet-cli`                                  |
| Desktop client fails         | Try web mode; check OS support and the installation guide                                        |
| Browser does not open        | Copy the URL printed in the terminal                                                             |
| Phone cannot connect         | Same network, local network permission, correct address, firewall rules, campus client isolation |
| API or unknown-control error | Compare installed Flet version and mobile client version; check current documentation            |
| Saving does not reload       | Verify `flet run` is still running and you edited the correct file; restart if needed            |

For diagnostics, run `flet run -v examples/01_hello.py` and capture the relevant error. Never post credentials or private network details publicly.

## 10. Completion checklist

- [ ] Python and VS Code configured.
- [ ] Virtual environment created and activated.
- [ ] Flet version recorded.
- [ ] Greeting application runs on desktop or documented fallback.
- [ ] Hot reload demonstrated.
- [ ] Browser preview tested at two viewport sizes.
- [ ] Physical phone tested or reason for fallback recorded.
- [ ] Counter modified and verified.

### Suggested evidence of completion

Save a short `SETUP.md` containing your OS, Python version, Flet version, tested modes, and any problems encountered. Include screenshots of the greeting and modified counter, preferably one from a physical phone. Do not include `.venv` or credentials. No submission deadline is assigned in this lesson draft.

## 11. Review questions

1. Why do we use a virtual environment?
2. What is the difference between a phone-sized viewport and an emulator?
3. Where does Python execute during mobile-client development?
4. Why might a phone fail to connect on campus Wi-Fi?
5. Does running in the Flet mobile client prove a standalone app can run offline? Explain.

## 12. References

- [Flet installation](https://flet.dev/docs/getting-started/installation/)
- [Creating a Flet app](https://flet.dev/docs/getting-started/create-flet-app/)
- [Running an app and hot reload](https://flet.dev/docs/getting-started/running-app/)
- [Testing on mobile](https://flet.dev/docs/getting-started/testing-on-mobile/)
- [CLI run reference](https://flet.dev/docs/cli/flet-run/)
- [Flet Studio](https://flet.dev/docs/studio/)
- [Chrome device mode](https://developer.chrome.com/docs/devtools/device-mode/)

**Next lesson:** Application anatomy — pages, controls, properties, and the control tree.
