import asyncio
from urllib.parse import urlsplit, urlunsplit
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException


def live_url(url):
    p = urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.netloc:
        raise ValueError('Expected HTTP(S) API origin')
    return urlunsplit(('wss' if p.scheme == 'https' else 'ws', p.netloc, '/live', '', ''))


async def watch(url, refresh, status):
    delay = 1
    while True:
        try:
            async with connect(live_url(url), open_timeout=5) as ws:
                status('Connected')
                async for message in ws:
                    # Notifications are invalidations, not authoritative data.
                    await refresh()
                    delay = 1
        except (OSError, TimeoutError, WebSocketException):
            pass
        status('Disconnected; reconnecting')
        await asyncio.sleep(delay)
        delay = min(30, delay * 2)
