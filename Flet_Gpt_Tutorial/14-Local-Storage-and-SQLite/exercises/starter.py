from dataclasses import dataclass

@dataclass(frozen=True)
class Equipment:
    id: str
    name: str
    available: int

# TODO: Create a SQLite repository with a nonnegative quantity constraint.
# TODO: Implement atomic checkout and return using parameterized SQL.
# TODO: Expose operations through FastAPI and cache successful reads locally.
# TODO: Test restart, rollback, insufficient stock and offline viewing.
