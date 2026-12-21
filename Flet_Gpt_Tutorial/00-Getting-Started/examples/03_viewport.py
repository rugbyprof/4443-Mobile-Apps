import sys
import flet as ft


def main(page: ft.Page):
    page.title = "Phone Preview"
    if "--phone-preview" in sys.argv:
        page.window.width = 393
        page.window.height = 852
    page.add(ft.Text("Phone-sized preview", size=24),
             ft.TextField(label="Name"), ft.Button(content="Continue"))


if __name__ == "__main__":
    ft.run(main)
