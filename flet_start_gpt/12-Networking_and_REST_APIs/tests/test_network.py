import sys
from pathlib import Path
import unittest
import httpx
from fastapi.testclient import TestClient
from backend.main import create_app
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from api_client import DeviceAPI, APIError

class BackendTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def test_health(self):
        self.assertEqual(self.client.get('/health').json(), {'status':'ok'})

    def test_crud(self):
        body = {'name':' Demo ', 'kind':'Light', 'online':True}
        r = self.client.post('/devices', json=body)
        self.assertEqual(r.status_code, 201)
        d = r.json(); key = d['id']; path = '/devices/'+key
        self.assertEqual(d['name'], 'Demo')
        self.assertEqual(self.client.get(path).json(), d)
        body['name'] = 'Changed'
        self.assertEqual(self.client.put(path,json=body).json()['id'], key)
        self.assertEqual(self.client.get('/devices',params={'query':'changed'}).json()[0]['id'],key)
        r = self.client.delete(path)
        self.assertEqual((r.status_code,r.content),(204,b''))
        self.assertEqual(self.client.get(path).status_code,404)

    def test_validation(self):
        self.assertEqual(self.client.post('/devices',json={'name':'  ','kind':'Light'}).status_code,422)
        self.assertEqual(self.client.post('/devices',json={'name':'X','kind':'Banana'}).status_code,422)

class ClientTests(unittest.TestCase):
    def test_retry_get(self):
        calls = []
        def handler(request):
            calls.append(request.method)
            if len(calls)==1:
                raise httpx.ConnectError('offline',request=request)
            return httpx.Response(200,json=[])
        api = DeviceAPI(transport=httpx.MockTransport(handler))
        self.assertEqual(api.list(),[])
        self.assertEqual(calls,['GET','GET'])

    def test_no_write_retry(self):
        calls = []
        def handler(request):
            calls.append(request.method)
            raise httpx.ReadTimeout('timeout',request=request)
        api = DeviceAPI(transport=httpx.MockTransport(handler))
        with self.assertRaises(APIError): api.create('X','Light')
        self.assertEqual(calls,['POST'])

    def test_http_error(self):
        api = DeviceAPI(transport=httpx.MockTransport(lambda r: httpx.Response(404,json={})))
        with self.assertRaisesRegex(APIError,'404'): api.delete('missing')

    def test_empty_delete(self):
        api = DeviceAPI(transport=httpx.MockTransport(lambda r: httpx.Response(204)))
        self.assertIsNone(api.delete('x'))

    def test_invalid_json(self):
        api = DeviceAPI(transport=httpx.MockTransport(lambda r: httpx.Response(200,text='not JSON')))
        with self.assertRaisesRegex(APIError,'invalid JSON'): api.list()
