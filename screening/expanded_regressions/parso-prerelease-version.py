import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    from parso.utils import _parse_version
    for version in ["3.10a9", "3.10b9", "3.10rc9"]:
        assert _parse_version(version) == (3, 10)
