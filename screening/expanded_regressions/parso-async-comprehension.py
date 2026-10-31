import parso

def errors(source, version="3.8"):
    grammar = parso.load_grammar(version=version)
    return list(grammar.iter_errors(grammar.parse(source)))

def test_issue():
    grammar = parso.load_grammar(version="3.6")
    code = "async def foo():\n    [1 async for a in b\n    ]"
    module = grammar.parse(code, error_recovery=False)
    assert module.get_code() == code
