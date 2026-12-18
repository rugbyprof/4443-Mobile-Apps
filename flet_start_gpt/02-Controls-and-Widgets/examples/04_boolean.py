import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    notifications = ft.Switch(label="Notifications", value=True)
    terms = ft.Checkbox(label="Accept terms", value=False)
    result = ft.Text()

    def changed(_event):
        result.value = f"Notifications: {notifications.value}; Terms: {terms.value}"
        page.update()

    notifications.on_change = changed
    terms.on_change = changed
    page.add(notifications, terms, result)
    changed(None)


if __name__ == "__main__":
    ft.run(main)
