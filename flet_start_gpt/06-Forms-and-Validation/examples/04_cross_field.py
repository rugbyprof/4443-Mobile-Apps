import flet as ft

def main(page: ft.Page):
    start = ft.TextField(label="Start hour (0–23)")
    end = ft.TextField(label="End hour (0–23)")
    status = ft.Text()
    def submit(_):
        values = []
        for field in (start, end):
            field.error_text = None
            try:
                n = int((field.value or "").strip())
                if not 0 <= n <= 23:
                    raise ValueError
                values.append(n)
            except ValueError:
                field.error_text = "Enter an hour from 0 to 23."
        if len(values) == 2 and values[0] >= values[1]:
            end.error_text = "End must be later than start."
        status.value = "Accepted." if len(values) == 2 and not end.error_text else "Correct the errors."
        page.update()
    page.add(start, end, ft.Button(content="Validate", on_click=submit), status)

if __name__ == "__main__":
    ft.run(main)
