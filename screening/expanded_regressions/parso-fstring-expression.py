import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    grammar = parso.load_grammar(version="3.8")
    for code in ['f"{x for x in [1]}"', 'f"{*x,}"']:
        module = grammar.parse(code, error_recovery=False)
        assert not list(grammar.iter_errors(module))
