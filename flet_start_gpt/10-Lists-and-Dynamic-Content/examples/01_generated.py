import flet as ft

def main(page: ft.Page):
    names = ["Temperature", "Humidity", "Light", "Battery"]
    page.add(ft.Column([ft.Text(name) for name in names]))

if __name__ == "__main__":
    ft.run(main)
