import os
import time
import httpx

BASE_URL = os.environ.get('LAB_API_URL', 'http://127.0.0.1:8000')

class APIError(Exception):
    pass

class DeviceAPI:
    def __init__(self, base_url=BASE_URL, transport=None):
        self.base_url = base_url.rstrip('/')
        self.transport = transport

    def request(self, method, path, **kwargs):
        # Only GET gets a bounded automatic retry. Never retry a write blindly.
        attempts = 2 if method == 'GET' else 1
        for attempt in range(attempts):
            try:
                with httpx.Client(base_url=self.base_url, timeout=5.0,
                                  transport=self.transport) as client:
                    response = client.request(method, path, **kwargs)
                    response.raise_for_status()
                    return None if response.status_code == 204 else response.json()
            except (httpx.ConnectError, httpx.TimeoutException) as exc:
                if attempt + 1 < attempts:
                    time.sleep(0.25)
                    continue
                suffix = ' Write outcome may be unknown; refresh before retrying.' if method != 'GET' else ''
                raise APIError('Connection failed or timed out.' + suffix) from exc
            except httpx.HTTPStatusError as exc:
                raise APIError(f'HTTP {exc.response.status_code}: {exc.response.reason_phrase}') from exc
            except httpx.RequestError as exc:
                raise APIError('Network request failed; refresh before repeating a write.') from exc
            except ValueError as exc:
                raise APIError('Server returned invalid JSON.') from exc

    def list(self, query='', status='all'):
        return self.request('GET', '/devices', params={'query': query, 'status': status})

    def create(self, name, kind, online=True):
        return self.request('POST', '/devices', json=dict(name=name, kind=kind, online=online))

    def update(self, key, name, kind, online):
        return self.request('PUT', f'/devices/{key}', json=dict(name=name, kind=kind, online=online))

    def delete(self, key):
        return self.request('DELETE', f'/devices/{key}')
