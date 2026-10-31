import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    from parso.utils import python_bytes_to_unicode
    assert python_bytes_to_unicode(b"# coding: latin-1\nvalue = '\xe9'\n") == "# coding: latin-1\nvalue = 'é'\n"
