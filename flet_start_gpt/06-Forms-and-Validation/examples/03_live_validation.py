import re
import flet as ft

def main(page: ft.Page):
    email = ft.TextField(label="Email", keyboard_type=ft.KeyboardType.EMAIL, max_length=254)
    status = ft.Text("Enter an email address.")
    def valid():
        return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", (email.value or "").strip()))
    def changed(_):
        email.error_text = None
        status.value = "Format looks plausible." if valid() else "Still editing…"
        page.update()
    def submit(_):
        email.error_text = None if valid() else "Check the email format."
        status.value = "Accepted format." if valid() else "Not accepted."
        page.update()
    email.on_change = changed
    email.on_submit = submit
    page.add(email, status, ft.Button(content="Submit", on_click=submit))

if __name__ == "__main__":
    ft.run(main)
