"""
errors.py - the exceptions every layer understands
==================================================
    ShedError             anything the user should be told about
      ValidationError     a value is wrong (a blank name, a badly shaped code)
      NotFound            no tool with that code
      Refused             the rules say no (it's on loan, too many tools, can't renew)
      StorageError        the storage failed (disk full, file damaged...)

Every one has .message (words for people) and .field: the form field
the message belongs under, or "form" when it isn't about one field.
The view model uses .field to put the message in the right place.
"""


class ShedError(Exception):
    def __init__(self, message: str, field: str = "form"):
        super().__init__(message)
        self.message = message
        self.field = field


class ValidationError(ShedError):
    pass


class NotFound(ShedError):
    def __init__(self, code: str):
        super().__init__(f"There's no tool {code}")
        self.code = code


class Refused(ShedError):
    pass


class StorageError(ShedError):
    """The storage failed. The original exception is kept as __cause__."""
