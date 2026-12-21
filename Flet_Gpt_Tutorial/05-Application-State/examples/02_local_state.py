import flet as ft

def main(page: ft.Page):
    count = 0
    label = ft.Text(size=30)
    def render():
        label.value = str(count)
        page.update()
    def increment(_event):
        nonlocal count
        count += 1
        render()
    def reset(_event):
        nonlocal count
        count = 0
        render()
    page.add(label, ft.Button(content="+1", on_click=increment),
             ft.Button(content="Reset", on_click=reset))
    render()

if __name__ == "__main__":
    ft.run(main)
