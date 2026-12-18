import flet as ft
from inventory import seeded

def main(page: ft.Page):
    model = seeded()
    results = ft.Column()
    query = ft.TextField(label="Search name or type")
    def render(e=None):
        rows = model.select(query.value or "")
        results.controls = [ft.Text(f"{d.name} — {d.kind}") for d in rows] or [ft.Text("No matching devices")]
        page.update()
    query.on_change = render
    page.add(query, results)
    render()

if __name__ == "__main__":
    ft.run(main)
