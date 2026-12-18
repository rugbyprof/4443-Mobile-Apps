import flet as ft

def main(page: ft.Page):
    state = {"apples": 0, "oranges": 0}
    labels = {key: ft.Text() for key in state}
    total = ft.Text(size=24)
    def render():
        for key, label in labels.items():
            label.value = f"{key}: {state[key]}"
        total.value = f"Total: {sum(state.values())}"
        page.update()
    def add(e):
        state[e.control.data] += 1
        render()
    for key in state:
        page.add(ft.Row([labels[key], ft.Button(content="Add", data=key, on_click=add)]))
    page.add(total)
    render()

if __name__ == "__main__":
    ft.run(main)
