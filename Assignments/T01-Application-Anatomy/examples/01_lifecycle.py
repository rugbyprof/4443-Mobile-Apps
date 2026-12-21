"""
Example 01 - The Life of a Flet App
===================================
What runs when? This example prints to the TERMINAL so you can watch the
order of events.

Run it in web mode, then open the same URL in a SECOND browser tab:
    flet run --web examples/01_lifecycle.py

Watch the terminal:
  * The "module level" line prints ONCE, when Python loads the file.
  * The "main() called" line prints once PER TAB. Every tab, window or phone
    that connects is a new *session* and gets its own call to main().
"""

import flet as ft

# ---------------------------------------------------------------------------
# 1. MODULE LEVEL - runs once, when Python imports/loads this file.
#    Values here are SHARED by every session (every user!).
# ---------------------------------------------------------------------------
print(">>> module level: the file is being loaded")

sessions_started = 0  # shared counter - fine for a demo, dangerous for user data


# ---------------------------------------------------------------------------
# 2. main(page) - runs once PER SESSION. Flet creates the Page and passes it in.
#    Variables created here belong to this session only.
# ---------------------------------------------------------------------------
def main(page: ft.Page):
    global sessions_started
    sessions_started += 1
    my_number = sessions_started  # local to THIS session

    print(f">>> main() called - session #{my_number} (id {page.session.id})")

    page.title = f"Session #{my_number}"
    page.padding = 24

    page.add(
        ft.Text(f"You are session #{my_number}", size=28, weight=ft.FontWeight.BOLD),
        ft.Text(f"Session id: {page.session.id}", selectable=True),
        ft.Text(
            "Open this app in another tab or on your phone and compare the "
            "numbers. Then look at the terminal.",
        ),
    )

    # Runs when this session's client goes away (tab closed, app quit).
    page.on_disconnect = lambda e: print(f">>> session #{my_number} disconnected")

    print(f">>> main() finished for session #{my_number} - now waiting for events")
    # main() returning does NOT end the app. The session stays alive and
    # Flet keeps listening for clicks, typing, resizes ... (Module 04).


# ---------------------------------------------------------------------------
# 3. ft.run(main) - starts Flet's server/client and registers main as the
#    function to call for each new session. Code after it is not reached
#    until the app shuts down.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print(">>> calling ft.run(main)")
    ft.run(main)
