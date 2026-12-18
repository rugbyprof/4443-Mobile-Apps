from backend.repository import Repository

def main():
    repo = Repository('data/demo.sqlite3')
    device = repo.add('Demo sensor', 'Light')
    print(repo.get(device.id))
    repo.edit(device.id, 'Updated sensor', 'Light', False)
    print(Repository('data/demo.sqlite3').get(device.id))
    repo.remove(device.id)

if __name__ == '__main__':
    main()
