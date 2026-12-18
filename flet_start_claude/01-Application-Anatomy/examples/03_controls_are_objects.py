"""
Example 03 - Controls Are Objects
=================================
ft.Text, ft.Icon, ft.Button ... are ordinary Python CLASSES. Each call such
as ft.Text("hi") creates an INSTANCE (an object) with PROPERTIES you can read
and change. Nothing appears on screen until the object is attached to the page.

Run it and compare the code with what you see:
    flet run examples/03_controls_are_objects.py
"""

import flet as ft


def main(page: ft.Page):
    page.title = "Controls Are Objects"
    page.padding = 24

    # 1) Set properties in the constructor ...
    title = ft.Text("Controls are objects", size=28, weight=ft.FontWeight.BOLD)

    # 2) ... or create first and set properties afterwards. Same result.
    subtitle = ft.Text()
    subtitle.value = "This text was configured after it was created."
    subtitle.color = ft.Colors.DEEP_PURPLE
    subtitle.italic = True

    # 3) Created but never added -> never shown. (It still exists in memory.)
    ghost = ft.Text("You will never see me")

    # 4) Hidden: attached to the page but visible=False.
    hidden = ft.Text("I am on the page but hidden", visible=False)

    # 5) Two names, ONE object. Assignment does not copy.
    label = ft.Text("Original text")
    same_label = label
    same_label.value = "Changed through the second name"  # label changes too!

    page.add(title, subtitle, hidden, label)

    # 6) page.controls is a normal list. page.add() == append + update.
    page.controls.append(ft.Text("Appended with page.controls.append()"))
    page.controls.insert(0, ft.Text("Inserted at index 0", color=ft.Colors.GREY))

    # Read properties back like any object:
    print("title.value      =", title.value)
    print("title.size       =", title.size)
    print("ghost on page?   =", ghost in page.controls)
    print("label is same_label? =", label is same_label)
    print("body control count =", len(page.controls))
    # We changed page.controls after page.add(). Flet notices and sends the
    # changes when main() returns (see Example 06 on updates).


if __name__ == "__main__":
    ft.run(main)
