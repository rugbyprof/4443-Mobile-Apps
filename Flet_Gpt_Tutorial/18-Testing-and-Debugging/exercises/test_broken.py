# Run explicitly: python -m pytest exercises/test_broken.py
from exercises.broken import BrokenStock

def test_checkout_all():
    stock = BrokenStock(5)
    stock.checkout(5)
    assert stock.available == 0

# TODO: write tests for negative checkout, over-return and invalid types.
