import flet as ft

def main(page: ft.Page):
    heading = ft.Text('Student Profile', size=28)
    heading.weight = ft.FontWeight.BOLD
    page.add(heading, ft.Text('Ada Lovelace'))

if __name__ == '__main__':
    ft.run(main)
