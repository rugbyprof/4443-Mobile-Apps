import os
import tempfile
import unittest
from pathlib import Path
from backend.repository import Repository
from examples.storage import save_json, load_json, save_cache, load_cache

class PersistenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.repo = Repository(self.path / 'db.sqlite3')

    def test_restart(self):
        d = self.repo.add('Lab A', 'Light')
        self.assertEqual(Repository(self.repo.path).get(d.id), d)

    def test_update_delete(self):
        d = self.repo.add('Lab A', 'Light')
        self.repo.edit(d.id, 'Lab B', 'Battery', False)
        self.assertEqual(self.repo.get(d.id).name, 'Lab B')
        self.repo.remove(d.id)
        with self.assertRaises(KeyError): self.repo.get(d.id)
        self.assertEqual(Repository(self.repo.path).select(), [])

    def test_rollback(self):
        with self.assertRaises(RuntimeError):
            with self.repo.transaction() as db:
                db.execute('INSERT INTO devices VALUES (?, ?, ?, ?)', ('x','X','Light',1))
                raise RuntimeError('abort')
        self.assertEqual(self.repo.select(), [])

    def test_parameterization(self):
        name = "x'); DROP TABLE devices;--"
        d = self.repo.add(name, 'Light')
        self.assertEqual(self.repo.get(d.id).name, name)

    def test_json(self):
        p = self.path / 'prefs.json'
        self.assertEqual(load_json(p, {}), {})
        save_json(p, {'dark': True})
        self.assertEqual(load_json(p, {}), {'dark': True})
        p.write_text('{')
        self.assertEqual(load_json(p, {}), {})

    def test_cache(self):
        p = self.path / 'cache.json'
        self.assertIsNone(load_cache(p))
        save_cache(p, [])
        self.assertEqual(load_cache(p)['records'], [])
        save_json(p, {'version': 99})
        self.assertIsNone(load_cache(p))

    def test_api_restart(self):
        from fastapi.testclient import TestClient
        from backend.main import create_app
        p = self.path / 'api.sqlite3'
        with TestClient(create_app(p)) as client:
            response = client.post('/devices', json={'name':'Lab A','kind':'Light'})
            self.assertEqual(response.status_code, 201)
            key = response.json()['id']
        with TestClient(create_app(p)) as client:
            self.assertEqual(client.get('/devices/'+key).status_code, 200)
            self.assertEqual(client.delete('/devices/'+key).status_code, 204)
            self.assertEqual(client.get('/devices/'+key).status_code, 404)
