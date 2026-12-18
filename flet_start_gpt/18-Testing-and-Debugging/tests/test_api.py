import pytest
from backend.repository import Repository

BODY = dict(name='Lab A', kind='Light', online=True)

def test_crud(client):
    assert client.get('/devices').json() == []
    response = client.post('/devices', json=BODY)
    assert response.status_code == 201
    key = response.json()['id']
    assert client.get('/devices/' + key).json()['name'] == 'Lab A'
    assert client.put('/devices/' + key, json={**BODY, 'name':'Lab B'}).status_code == 200
    assert client.get('/devices/' + key).json()['name'] == 'Lab B'
    assert client.delete('/devices/' + key).status_code == 204
    assert client.get('/devices/' + key).status_code == 404

@pytest.mark.parametrize('name', ['', '   ', 'x'*41])
def test_invalid_name(client, name):
    assert client.post('/devices', json={**BODY, 'name':name}).status_code == 422
    assert client.get('/devices').json() == []

def test_restart(tmp_path):
    path = tmp_path / 'db.sqlite3'
    row = Repository(path).add(**BODY)
    assert Repository(path).get(row.id).name == 'Lab A'

def test_rollback(tmp_path):
    repo = Repository(tmp_path / 'db.sqlite3')
    with pytest.raises(RuntimeError):
        with repo.transaction() as db:
            db.execute('BEGIN')
            db.execute('CREATE TABLE rollback_demo (x INTEGER)')
            db.execute('INSERT INTO rollback_demo VALUES (1)')
            raise RuntimeError('simulated failure')
    with repo.transaction() as db:
        assert db.execute("SELECT name FROM sqlite_master WHERE name='rollback_demo'").fetchone() is None
