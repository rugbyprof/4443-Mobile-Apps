"""
errors.py - the exceptions every layer understands
==================================================
Each layer speaks this language, so a screen never has to know about
sqlite3.IntegrityError or KeyError. The repository TRANSLATES storage
errors into these; the service raises them for broken rules; the view
model turns them into messages and field errors.

    InventoryError            anything the user should be told about
      ValidationError         a value breaks a rule; .field says which field
        DuplicateSku          that SKU is taken (field "sku")
      NotFound                no item with that SKU
      InsufficientStock       issuing more than there is; .available
      StorageError            the storage failed (disk full, file locked...)

Every one has .message: words for people, not for programmers.
"""


class InventoryError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ValidationError(InventoryError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field


class DuplicateSku(ValidationError):
    def __init__(self, sku: str):
        super().__init__("sku", f"{sku} is already in use")
        self.sku = sku


class NotFound(InventoryError):
    def __init__(self, sku: str):
        super().__init__(f"There's no item {sku}")
        self.sku = sku


class InsufficientStock(InventoryError):
    def __init__(self, sku: str, available: int, wanted: int):
        super().__init__(f"Only {available} in stock")
        self.available = available


class StorageError(InventoryError):
    """The storage failed. The original exception is kept as __cause__."""
