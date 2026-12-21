import flet as ft
from lab_monitor.config import Config
from lab_monitor.repositories import RemoteRepository
from lab_monitor.services import InventoryService
from lab_monitor.state import InventoryViewModel
from lab_monitor.views import mount

async def main(page: ft.Page):
    config = Config.from_env()
    service = InventoryService(RemoteRepository(config.api_url), config.cache_path)
    await mount(page, InventoryViewModel(service), config.api_url)

if __name__ == '__main__':
    ft.run(main)
