import flet as ft


def main(page: ft.Page):
    page.title = "Flet Controls"
    page.padding = 16
    page.scroll = ft.ScrollMode.AUTO
    label = ft.Text("Volume: 50%")
    progress = ft.ProgressBar(value=0.5)

    def changed(e):
        volume = e.control.value
        label.value = f"Volume: {volume:.0f}%"
        progress.value = volume / 100
        page.update()

    page.add(label, ft.Slider(min=0, max=100, divisions=10, value=50,
                              on_change=changed), progress)


if __name__ == "__main__":
    ft.run(main)
