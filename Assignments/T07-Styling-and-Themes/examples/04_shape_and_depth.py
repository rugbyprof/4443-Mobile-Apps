"""
Example 04 - Shape and Depth
============================
A card builder. Move the sliders and the card changes; the code
underneath is the Container you'd write to get exactly that card.

    ft.Container(
        border_radius=16,                        # round corners
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        shadow=ft.BoxShadow(blur_radius=12, offset=ft.Offset(0, 4),
                            color=ft.Colors.with_opacity(0.3, ft.Colors.SHADOW)),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,  # children obey the corners
        ...
    )

Things to try:
  * Turn CLIP off with a big radius. The coloured banner's square corners
    poke out of the rounded card: border_radius rounds the Container's
    own background and border, NOT its children. Clipping trims them.
  * Turn the shadow up, then switch to dark mode. Shadows almost vanish
    on a dark surface. In dark mode, depth comes from LIGHTER surfaces
    (surface_container_high...) more than from shadows.
  * GRADIENT: the banner fades from `primary` to `tertiary`. Roles work
    in gradients too, so it changes with the theme.

Shadows and borders are both ways to say "this is a separate thing".
Pick one per element; a card with a heavy border AND a heavy shadow
looks fussy.

Run it:
    flet run examples/04_shape_and_depth.py
"""

import flet as ft

MONO = "https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexmono/IBMPlexMono-Regular.ttf"


def card_code(radius, border, shadow, pad, gradient, clip) -> str:
    """The Python for the card on screen, as text (wrapped to fit a phone)."""
    lines = ["ft.Container(", "    bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,"]
    if radius:
        lines.append(f"    border_radius={radius},")
    if border:
        lines += [f"    border=ft.Border.all({border},", "        ft.Colors.OUTLINE_VARIANT),"]
    if shadow:
        lines += [
            "    shadow=ft.BoxShadow(",
            f"        blur_radius={shadow},",
            f"        offset=ft.Offset(0, {shadow // 3}),",
            "        color=ft.Colors.with_opacity(",
            "            0.3, ft.Colors.SHADOW)),",
        ]
    if clip:
        lines.append("    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,")
    lines.append("    content=ft.Column([")
    if gradient:
        lines += [
            "        ft.Container(height=56,",
            "            gradient=ft.LinearGradient(",
            "                colors=[ft.Colors.PRIMARY,",
            "                        ft.Colors.TERTIARY])),",
        ]
    else:
        lines += ["        ft.Container(height=56,", "            bgcolor=ft.Colors.PRIMARY),"]
    lines += [f"        ft.Container(padding={pad}, ...),", "    ]),", ")"]
    return "\n".join(lines)


@ft.component
def PreviewCard(radius, border, shadow, pad, gradient, clip):
    banner = ft.Container(
        height=56,
        bgcolor=None if gradient else ft.Colors.PRIMARY,
        gradient=ft.LinearGradient(colors=[ft.Colors.PRIMARY, ft.Colors.TERTIARY]) if gradient else None,
        padding=ft.Padding.only(left=pad),
        alignment=ft.Alignment.CENTER_LEFT,
        content=ft.Text("Trail run", theme_style=ft.TextThemeStyle.TITLE_LARGE, color=ft.Colors.ON_PRIMARY),
    )
    return ft.Container(
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        border_radius=radius,
        border=ft.Border.all(border, ft.Colors.OUTLINE_VARIANT) if border else None,
        shadow=ft.BoxShadow(
            blur_radius=shadow,
            offset=ft.Offset(0, shadow // 3),
            color=ft.Colors.with_opacity(0.3, ft.Colors.SHADOW),
        ) if shadow else None,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS if clip else ft.ClipBehavior.NONE,
        content=ft.Column(
            spacing=0,
            controls=[
                banner,
                ft.Container(
                    padding=pad,
                    content=ft.Column(
                        spacing=4,
                        controls=[
                            ft.Text("Saturday · 8.4 km · 312 m climb", color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Text("Muddy after the rain. Bring the good shoes.", color=ft.Colors.ON_SURFACE),
                        ],
                    ),
                ),
            ],
        ),
    )


@ft.component
def LabeledSlider(label, value, low, high, step, on_change):
    return ft.Row(
        spacing=0,
        controls=[
            ft.Text(f"{label}  {value}", width=96, size=13),
            ft.Slider(
                value=value,
                min=low,
                max=high,
                divisions=(high - low) // step,
                expand=True,
                on_change=lambda e: on_change(int(e.control.value)),
            ),
        ],
    )


@ft.component
def App():
    radius, set_radius = ft.use_state(16)
    border, set_border = ft.use_state(0)
    shadow, set_shadow = ft.use_state(12)
    pad, set_pad = ft.use_state(16)
    gradient, set_gradient = ft.use_state(False)
    clip, set_clip = ft.use_state(True)
    dark, set_dark = ft.use_state(False)

    ft.context.page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT

    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=6,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Shape and depth", theme_style=ft.TextThemeStyle.HEADLINE_SMALL),
            ft.Container(
                padding=ft.Padding.symmetric(vertical=12),
                content=PreviewCard(radius, border, shadow, pad, gradient, clip),
            ),
            LabeledSlider("Radius", radius, 0, 40, 4, set_radius),
            LabeledSlider("Border", border, 0, 4, 1, set_border),
            LabeledSlider("Shadow", shadow, 0, 30, 3, set_shadow),
            LabeledSlider("Padding", pad, 8, 32, 4, set_pad),
            ft.Row(
                wrap=True,
                controls=[
                    ft.Switch(label="Clip", value=clip, on_change=lambda e: set_clip(e.control.value)),
                    ft.Switch(label="Gradient", value=gradient, on_change=lambda e: set_gradient(e.control.value)),
                    ft.Switch(label="Dark", value=dark, on_change=lambda e: set_dark(e.control.value)),
                ],
            ),
            ft.Container(
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                border_radius=8,
                padding=12,
                content=ft.Text(
                    card_code(radius, border, shadow, pad, gradient, clip),
                    font_family="Mono",
                    size=11,
                    color=ft.Colors.ON_SURFACE,
                    selectable=True,
                ),
            ),
        ],
    )


def main(page: ft.Page):
    page.title = "Shape and depth"
    page.padding = 20
    page.fonts = {"Mono": MONO}
    page.theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.dark_theme = ft.Theme(color_scheme_seed=ft.Colors.GREEN)
    page.theme_mode = ft.ThemeMode.LIGHT
    if not page.web:
        page.window.width = 393
        page.window.height = 852
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
