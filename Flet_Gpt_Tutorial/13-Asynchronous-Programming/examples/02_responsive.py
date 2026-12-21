import asyncio
import flet as ft

async def main(page: ft.Page):
    status = ft.Text('Ready')
    count = ft.Text('0')
    async def wait(e):
        slow.disabled = True
        status.value = 'Waiting...'
        page.update()
        try:
            await asyncio.sleep(3)
            status.value = 'Finished'
        finally:
            slow.disabled = False
            page.update()
    async def click(e):
        count.value = str(int(count.value) + 1)
        page.update()
    slow = ft.Button(content='Wait 3 seconds', on_click=wait)
    page.add(status, slow, count, ft.Button(content='Count', on_click=click))

if __name__ == '__main__':
    ft.run(main)
