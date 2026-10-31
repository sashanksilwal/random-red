def test_issue():
    from engfmt import Quantity
    for value in [0, 1, -2]:
        quantity = Quantity(value)
        assert float(quantity) == float(value)
        assert isinstance(quantity.to_float(), float)
