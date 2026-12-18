import flet as ft


def main(page: ft.Page):
    page.title = "Notification Preferences"
    page.scroll = ft.ScrollMode.AUTO
    summary = ft.Text("Not applied")
    # TODO: Create name, notification, priority and frequency controls.
    def apply(_event):
        # TODO: Read control values and display a summary.
        pass
    def reset(_event):
        # TODO: Restore defaults and update the interface.
        pass
    page.add(ft.Text("Notification Preferences", size=28),
             ft.Button(content="Apply", on_click=apply),
             ft.Button(content="Reset", on_click=reset), summary)


if __name__ == "__main__":
    ft.run(main)
