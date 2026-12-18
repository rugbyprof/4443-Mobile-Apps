"""
Example 02 - One Test, Many Cases
=================================
Parsing is where bugs hide: "12", " 12 ", "", "-3", "1e3", "4.35",
"4.355", "$12", "nan"... Writing a test function for each is tedious,
so you write ONE and give pytest a table:

    @pytest.mark.parametrize("text, cents", [("4.35", 435), ("$12", 1200)])
    def test_money(text, cents): ...

pytest runs it once per row and names each run after its values
(`test_money[4.35-435]`), so a failure says exactly which row broke.

For "this must FAIL", use `pytest.raises`: the test passes only if the
block raises that exception. `match=` also checks the message (a
regular expression), so you know it failed for the RIGHT reason.

Pick the rows on purpose (README 1.4):
  * typical values         "12", "4.35"
  * boundaries             "0", "0.01", the largest allowed
  * just past a boundary   "-1", "4.355"
  * weird input            "", "  ", "abc", "nan", "1e3", "²", "١٢" (Arabic digits)

These tables found real bugs in Module 15's forms.py (now fixed in both
modules, README 1.4): "²" crashed parse_whole, and money() wrote
"$1,234.56", which parse_money then refused.
"""

import pytest

from inventory.forms import FieldError, item_from_fields, money, parse_money, parse_whole


@pytest.mark.parametrize("text, expected", [
    ("12", 12),
    (" 12 ", 12),          # spaces around are fine
    ("0", 0),              # the smallest allowed
    ("007", 7),
])
def test_parse_whole_accepts(text, expected):
    assert parse_whole(text, "quantity") == expected


@pytest.mark.parametrize("text", ["", "  ", "-3", "1.5", "1e3", "twelve", "²", "١٢"],
                         ids=["blank", "spaces", "negative", "decimal", "exponent", "words",
                              "superscript-two", "arabic-indic"])
def test_parse_whole_refuses(text):
    with pytest.raises(FieldError, match="whole number") as caught:
        parse_whole(text, "quantity")
    assert caught.value.field == "quantity"          # the error says WHICH field


def test_a_blank_whole_number_can_have_a_default():
    assert parse_whole("", "quantity", blank=0) == 0


@pytest.mark.parametrize("text, cents", [
    ("4.35", 435),         # the float trap: int(4.35 * 100) is 434
    ("0.01", 1),
    ("$12", 1200),
    ("12.5", 1250),
    ("", 0),               # blank means free
    ("1000000", 100000000),
    ("1,234.56", 123456),  # the way money() writes it
], ids=["float-trap", "one-cent", "dollar-sign", "one-decimal", "blank", "a-million", "thousands"])
def test_parse_money_accepts(text, cents):
    assert parse_money(text) == cents


@pytest.mark.parametrize("text, message", [
    ("abc", "like 4.35"),
    ("nan", "like 4.35"),
    ("-1", "like 4.35"),
    ("1e3", "like 4.35"),
    ("1,2,3", "like 4.35"),
    ("١٢", "like 4.35"),
    ("4.355", "2 digits"),
])
def test_parse_money_refuses(text, message):
    with pytest.raises(FieldError, match=message):
        parse_money(text)


@pytest.mark.parametrize("cents", [0, 1, 99, 435, 123456, 100000000])
def test_money_and_parse_money_are_opposites(cents):
    # A round trip: format, then parse. Whatever the number, you get it back.
    assert parse_money(money(cents)) == cents


def test_a_form_reports_every_problem_at_once():
    _, errors = item_from_fields({"sku": "x", "name": "", "category": "", "quantity": "lots", "unit_cost": "1.234"})
    assert set(errors) == {"sku", "name", "category", "quantity", "unit_cost"}
