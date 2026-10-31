def test_issue():
    from mdutils.tools.TableOfContents import TableOfContents
    result = TableOfContents().create_table_of_contents(["Hello, World!"], depth=1)
    assert "[Hello, World!](#hello-world)" in result
