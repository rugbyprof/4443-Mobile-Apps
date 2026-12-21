import pytest
from checkout import Stock

def test_checkout(stock):
    stock.checkout(2)
    assert stock.available == 3
    assert stock.checked_out == 2

@pytest.mark.parametrize('quantity', [0, -1, 6, 1.5, True, '2'])
def test_invalid_checkout(stock, quantity):
    with pytest.raises(ValueError):
        stock.checkout(quantity)
    assert stock.available == 5

@pytest.mark.parametrize('quantity', [1, 5])
def test_boundary(stock, quantity):
    stock.checkout(quantity)
    assert stock.available == 5 - quantity
    stock.return_items(quantity)
    assert stock.available == 5

def test_overreturn(stock):
    stock.checkout(1)
    with pytest.raises(ValueError):
        stock.return_items(2)
    assert stock.checked_out == 1

def test_invalid_initial_state():
    with pytest.raises(ValueError):
        Stock(2, 3)
