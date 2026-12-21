import flet as ft

def main(page: ft.Page):
    page.title = 'Application Anatomy'
    page.padding = 20
    page.add(ft.Text('Hello, Flet!', size=28))

if __name__ == '__main__':
    ft.run(main)
