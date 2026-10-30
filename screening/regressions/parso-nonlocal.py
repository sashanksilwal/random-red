import parso

def test_nonlocal_binding_to_outer_parameter():
    grammar = parso.load_grammar(version="3.9")
    cases = ["def f(a):\n    def g():\n        nonlocal a\n", "def f(a, b):\n    def g():\n        nonlocal b\n        nonlocal a\n", "def f(a):\n    def g():\n        def h():\n            nonlocal a\n"]
    for code in cases:
        compile(code, "<regression>", "exec")
        assert not list(grammar.iter_errors(grammar.parse(code)))

def test_assignment_before_nonlocal_still_rejected():
    grammar = parso.load_grammar(version="3.9")
    code = "def f(a):\n    def g():\n        a = 10\n        nonlocal a\n"
    assert list(grammar.iter_errors(grammar.parse(code)))
