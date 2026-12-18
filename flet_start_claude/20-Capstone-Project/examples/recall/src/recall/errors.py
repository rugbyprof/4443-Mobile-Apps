"""
errors.py - every way Recall can say "no"
=========================================
Each layer raises these, never sqlite3 or httpx errors, so the screens
need one `except RecallError` (in state.py) and nothing else (Module 15).

    RecallError
    ├── ValidationError   bad input; .field says which box it's about
    ├── DuplicateName     a deck name (or library deck) that's already there
    ├── NotFound          no such deck or card (deleted in the meantime?)
    ├── StorageError      the database couldn't be read or written
    └── LibraryError      the deck library couldn't be reached or made no sense
"""


class RecallError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ValidationError(RecallError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


class DuplicateName(ValidationError):
    def __init__(self, message: str, field: str = "name"):
        super().__init__(field, message)


class NotFound(RecallError):
    pass


class StorageError(RecallError):
    pass


class LibraryError(RecallError):
    pass
