"""errors.py - everything the rules can refuse. Each has a message for the screen."""


class GymError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class ValidationError(GymError):
    """Bad input: no name, a class with no spaces."""


class NotFound(GymError):
    """No class with that id."""


class BookingClosed(GymError):
    """Too early (booking hasn't opened) or too late (the class has started)."""


class AlreadyBooked(GymError):
    """The member is already on this class, booked or waiting."""


class TooManyBookings(GymError):
    """The member already has MAX_UPCOMING classes booked."""


class NotBooked(GymError):
    """Cancelling a class the member isn't on."""


class CancelTooLate(GymError):
    """A booked place can only be cancelled up to CANCEL_DEADLINE before the start."""
