import pytest
from parso import load_grammar


def test_resolve_context_expressions_from_nested_with_targets():
    grammar = load_grammar(version='3.9')
    statement = grammar.parse('with A as X.Y, B as (Z), C as Q[0], D as (a, (b, c)): pass\n').children[0]
    targets = statement.get_defined_names(include_setitem=True)
    assert [statement.get_test_node_from_name(name).value for name in targets] == ['A', 'B', 'C', 'D', 'D', 'D']
    unrelated_name = grammar.parse('unrelated').children[0]
    with pytest.raises(ValueError):
        statement.get_test_node_from_name(unrelated_name)
