# Intentionally defective. Do not import this in production.
class BrokenStock:
    def __init__(self, total):
        self.total = total
        self.checked_out = 0

    @property
    def available(self):
        return self.total - self.checked_out

    def checkout(self, quantity):
        if quantity >= self.available:
            raise ValueError('Not enough stock')
        self.checked_out += quantity

    def return_items(self, quantity):
        self.checked_out -= quantity
