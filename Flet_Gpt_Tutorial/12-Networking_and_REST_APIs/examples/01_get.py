import httpx
from api_client import BASE_URL

response = httpx.get(f'{BASE_URL}/devices', timeout=5)
print(response.status_code)
response.raise_for_status()
for device in response.json():
    print(device['id'], device['name'], device['kind'])
