from dataclasses import dataclass

KINDS = ('Temperature', 'Humidity', 'Light', 'Battery')

@dataclass(frozen=True)
class Device:
    id: str
    name: str
    kind: str
    online: bool

    @classmethod
    def from_dict(cls, row):
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in ('id', 'name', 'kind')) or type(row.get('online')) is not bool:
            raise ValueError('Invalid device record')
        if not row['id'] or row['kind'] not in KINDS:
            raise ValueError('Invalid device identity or type')
        return cls(row['id'], row['name'], row['kind'], row['online'])
