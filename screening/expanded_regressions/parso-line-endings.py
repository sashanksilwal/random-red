import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    grammar = parso.load_grammar(version="3.8")
    for code in ["x = 1\r\n", "x = 1\r"]:
        assert not list(grammar._get_normalizer_issues(grammar.parse(code)))
