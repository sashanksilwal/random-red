import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    source = "[x for x in range(10) if lambda: 1]"
    assert not errors(source, "3.8")
    assert errors(source, "3.9")
    assert not errors("[x for x in range(10) if (lambda: 1)]", "3.9")
