import pytest
from parso import load_grammar


@pytest.mark.parametrize('version, source, valid', [
    ('3.9', '{x := 1, 2, 3}', True),
    ('3.9', '{x := i * i for i in range(4)}', True),
    ('3.9', 'items[index := 1]', False),
    ('3.10', 'items[index := 1]', True),
    ('3.10', 'items[left := 0, right := 1]', True),
    ('3.9', 'items[index := 1:2]', False),
    ('3.10', '{x := 1: 2}', False),
    ('3.9', '{(x := 1): (y := 2)}', True),
])
def test_walrus_in_container_syntax(version, source, valid):
    grammar = load_grammar(version=version)
    assert (not list(grammar.iter_errors(grammar.parse(source)))) is valid
