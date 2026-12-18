import flet as ft

EQUIPMENT = {"esp32": "ESP32", "pi": "Raspberry Pi", "arduino": "Arduino"}

def main(page: ft.Page):
    counts = dict.fromkeys(EQUIPMENT, 0)
    history = []
    # TODO: implement route parsing, dashboard, equipment details, history.
    # TODO: checkout/return mutate counts; return cannot go below zero.
    # TODO: rebuild views from route; keep counts/history outside render.
    # TODO: handle unknown IDs and back navigation.
    page.add(ft.Text("Equipment checkout — implement the screens"))

if __name__ == "__main__":
    ft.run(main)
