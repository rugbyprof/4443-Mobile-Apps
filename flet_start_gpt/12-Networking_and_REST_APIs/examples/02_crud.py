from api_client import DeviceAPI, APIError

api = DeviceAPI()
try:
    device = api.create('Demo sensor', 'Light')
    key = device['id']
    print('Created:', device)
    print('Updated:', api.update(key, 'Renamed sensor', 'Light', False))
    print('Search:', api.list(query='Renamed'))
    api.delete(key)
    print('Deleted:', key)
except APIError as exc:
    print(exc)
