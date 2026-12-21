"""
Example 02 - Images
===================
ft.Image shows a picture from:
  * your app's ASSETS folder  ->  src="landscape.png"
  * the internet              ->  src="https://..."

Assets live in a folder called `assets` NEXT TO the script being run
(here: examples/assets/). Anything you put there ships with your app when
you package it later (Module 19).

Run it:
    flet run examples/02_images.py
"""

import flet as ft

ONLINE_PHOTO = "https://picsum.photos/id/1025/400/300"  # needs internet


def labelled(label: str, control: ft.Control) -> ft.Column:
    return ft.Column(
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[control, ft.Text(label, theme_style=ft.TextThemeStyle.LABEL_MEDIUM)],
    )


def fit_demo(fit: ft.BoxFit) -> ft.Column:
    """The same image squeezed into the same 100x100 box with a different fit."""
    return labelled(
        fit.name,
        ft.Container(
            width=100,
            height=100,
            bgcolor=ft.Colors.GREY_300,
            content=ft.Image(src="landscape.png", fit=fit),
        ),
    )


def main(page: ft.Page):
    page.title = "Images"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    page.add(
        ft.Text("A local asset", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Image(
            src="landscape.png",
            width=360,
            border_radius=16,  # rounded corners
            semantics_label="Mountains at sunset",  # read aloud by screen readers
        ),
        ft.Divider(),

        ft.Text("fit: how an image fills its box", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Row(
            wrap=True,
            spacing=12,
            controls=[fit_demo(f) for f in (ft.BoxFit.CONTAIN, ft.BoxFit.COVER, ft.BoxFit.FILL)],
        ),
        ft.Divider(),

        ft.Text("An image from the internet", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Image(
            src=ONLINE_PHOTO,
            width=360,
            height=200,
            fit=ft.BoxFit.COVER,
            border_radius=16,
            # Shown instead if the download fails (offline, bad URL ...)
            error_content=ft.Container(
                width=360,
                height=200,
                bgcolor=ft.Colors.GREY_200,
                border_radius=16,
                alignment=ft.Alignment.CENTER,
                content=ft.Text("Could not load the photo (offline?)"),
            ),
        ),
        ft.Divider(),

        ft.Text("Images inside other controls", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
        ft.Row(
            controls=[
                ft.CircleAvatar(foreground_image_src="landscape.png", radius=32),
                ft.CircleAvatar(foreground_image_src=ONLINE_PHOTO, radius=32, content=ft.Text("?")),
            ]
        ),
    )


if __name__ == "__main__":
    ft.run(main)
