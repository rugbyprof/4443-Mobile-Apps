import flet as ft
from layout_policy import orientation

def main(page: ft.Page):
    page.title = "Viewport inspector"
    info = ft.Text(size=24)
    def resize(_event=None):
        w, h = page.width, page.height
        info.value = (f"{w:.0f} × {h:.0f} logical px — {orientation(w, h)}"
                      if w is not None and h is not None else "Waiting for dimensions")
        page.update()
    page.on_resize = resize
    page.add(info)
    resize()

if __name__ == "__main__":
    ft.run(main)
