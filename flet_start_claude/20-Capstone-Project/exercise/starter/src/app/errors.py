"""
errors.py - every way your app can say "no" (Module 15)
=======================================================
Layers raise these, never sqlite3 or httpx errors, so the view model
needs one `except AppError`. Add your own kinds (Recall has
DuplicateName and LibraryError).
"""


class AppError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ValidationError(AppError):
    """Bad input. .field says which box it's about."""

    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


class NotFound(AppError):
    pass


class StorageError(AppError):
    pass
