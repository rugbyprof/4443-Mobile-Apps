import flet as ft

def main(page: ft.Page):
    counts = {"ESP32": 3, "Arduino": 4, "Raspberry Pi": 2}
    listing = ft.Column()
    def render():
        listing.controls = [ft.Text(f"{name}: {count}") for name, count in counts.items()]
        # TODO: add checkout and return actions using stable equipment names.
        page.update()
    # TODO: confirm checkout, validate quantity, notify success, support undo.
    page.add(ft.Text("Equipment checkout", size=26), listing)
    render()

if __name__ == "__main__":
    ft.run(main)
