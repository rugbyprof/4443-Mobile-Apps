import flet as ft
from validation import validate, MAJORS

def main(page: ft.Page):
    page.title = "Student Registration"
    page.scroll = ft.ScrollMode.AUTO
    records = []
    name = ft.TextField(label="Name", max_length=80)
    email = ft.TextField(label="Email", keyboard_type=ft.KeyboardType.EMAIL, max_length=254)
    credits = ft.TextField(label="Credits (1–18)", keyboard_type=ft.KeyboardType.NUMBER)
    major = ft.Dropdown(label="Major", options=[ft.DropdownOption(key=m, text=m) for m in MAJORS])
    confirmed = ft.Checkbox(label="I confirm the information is correct.")
    confirm_error = ft.Text(color=ft.Colors.RED_700)
    status = ft.Text()
    summary = ft.Text("No registrations yet.")
    fields = {"name": name, "email": email, "credits": credits, "major": major}
    def clear_errors():
        for field in fields.values():
            field.error_text = None
        confirm_error.value = ""
    def reset_draft(_=None):
        for field in (name, email, credits):
            field.value = ""
        major.value = None
        confirmed.value = False
        clear_errors()
        status.value = "Draft cleared; saved records unchanged."
        page.update()
    def submit(_):
        record, errors = validate(name.value, email.value, credits.value, major.value, confirmed.value)
        clear_errors()
        for key, field in fields.items():
            field.error_text = errors.get(key)
        confirm_error.value = errors.get("confirmed", "")
        if record is None:
            status.value = "Not saved. Correct the highlighted fields."
        else:
            records.append(record)
            reset_draft()
            status.value = "Registration saved for this session."
            summary.value = f"Saved: {len(records)} | Latest: {record.name}, {record.credits} credits"
        page.update()
    page.add(ft.Text("Student registration", size=26), name, email, credits, major,
             confirmed, confirm_error, ft.Row([ft.Button(content="Register", on_click=submit),
             ft.Button(content="Clear draft", on_click=reset_draft)], wrap=True), status, summary)

if __name__ == "__main__":
    ft.run(main)
