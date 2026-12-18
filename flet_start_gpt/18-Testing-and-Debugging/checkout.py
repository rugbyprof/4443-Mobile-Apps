from dataclasses import dataclass

@dataclass
class Stock:
    total: int
    checked_out: int = 0

    def __post_init__(self):
        if type(self.total) is not int or type(self.checked_out) is not int or not 0 <= self.checked_out <= self.total:
            raise ValueError("Invalid stock")

    @property
    def available(self):
        return self.total - self.checked_out

    def checkout(self, quantity):
        if type(quantity) is not int or not 1 <= quantity <= self.available:
            raise ValueError("Invalid checkout quantity")
        self.checked_out += quantity

    def return_items(self, quantity):
        if type(quantity) is not int or not 1 <= quantity <= self.checked_out:
            raise ValueError("Invalid return quantity")
        self.checked_out -= quantity
