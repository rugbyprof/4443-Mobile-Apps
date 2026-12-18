import flet as ft
from uuid import uuid4

def main(page: ft.Page):
    session_label = uuid4().hex[:8]
    state = {"count": 0}
    label = ft.Text("0")
    def increment(_event):
        state["count"] += 1
        label.value = str(state["count"])
        page.update()
    page.add(ft.Text(f"Demo instance: {session_label}"), label,
             ft.Button(content="+1", on_click=increment))

if __name__ == "__main__":
    ft.run(main)
