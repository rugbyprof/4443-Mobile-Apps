from dataclasses import dataclass, field
import httpx
from .models import Device

@dataclass
class InventoryViewModel:
    service: object
    records: list[Device] = field(default_factory=list)
    query: str = ''
    busy: bool = False
    live: bool = False
    message: str = 'Not loaded'

    @property
    def visible(self):
        q = self.query.strip().casefold()
        return sorted((d for d in self.records if q in (d.name + ' ' + d.kind).casefold()), key=lambda d: (d.name.casefold(), d.id))

    async def _refresh(self):
        try:
            self.records = await self.service.fetch()
        except (httpx.HTTPError, ValueError):
            self.live = False
            self.message = 'Refresh failed; displayed records may be stale'
            try:
                cached = await self.service.cached()
                if cached is not None:
                    self.records, stamp = cached
                    self.message = 'Cached snapshot: ' + stamp
            except (OSError, ValueError):
                pass
            return
        self.live = True
        self.message = 'Live inventory'
        try:
            await self.service.cache(self.records)
        except OSError:
            self.message = 'Live inventory; cache could not be saved'

    async def refresh(self):
        if self.busy:
            return
        self.busy = True
        try:
            await self._refresh()
        finally:
            self.busy = False

    async def mutate(self, operation, *args):
        if self.busy or not self.live:
            return False
        self.busy = True
        try:
            try:
                await operation(*args)
            except ValueError as exc:
                self.message = str(exc)
                return False
            except (httpx.HTTPError, KeyError):
                self.live = False
                self.message = 'Write not confirmed; refresh before retrying'
                return False
            await self._refresh()
            return True
        finally:
            self.busy = False

    async def create(self, name, kind):
        return await self.mutate(self.service.create, name, kind)

    async def remove(self, key):
        return await self.mutate(self.service.remove, key)
