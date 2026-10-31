import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    assert errors("class X(base for base in bases): pass")
    assert not errors("class X(Base): pass")
