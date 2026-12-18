import flet as ft

def main(page: ft.Page):
    credits = ft.TextField(label="Credits", keyboard_type=ft.KeyboardType.NUMBER)
    result = ft.Text()
    def submit(_):
        try:
            n = int((credits.value or "").strip())
            if not 1 <= n <= 18:
                raise ValueError
        except ValueError:
            credits.error_text = "Enter a whole number from 1 to 18."
            result.value = "Not accepted."
        else:
            credits.error_text = None
            result.value = f"Accepted: {n} credits"
        page.update()
    page.add(credits, ft.Button(content="Validate", on_click=submit), result)

if __name__ == "__main__":
    ft.run(main)
