import parso

def test_keyword_only_required_after_default():
    grammar = parso.load_grammar(version="3.9")
    for signature in ["*args, c=2, d", "*, c=2, d", "a, b=1, *args, c=2, d", "a, b=1, *, c=2, d"]:
        code = "def f(" + signature + "):\n    pass\n"
        compile(code, "<regression>", "exec")
        assert not list(grammar.iter_errors(grammar.parse(code))), signature

def test_invalid_positional_parameter_still_rejected():
    grammar = parso.load_grammar(version="3.9")
    assert list(grammar.iter_errors(grammar.parse("def f(a=1, b):\n    pass\n")))
