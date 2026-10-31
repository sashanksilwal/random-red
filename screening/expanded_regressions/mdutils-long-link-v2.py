def test_issue():
    from mdutils.mdutils import MdUtils
    link = "[" + "documentation " * 20 + "](https://example.com/target)"
    for method in ["new_line", "new_paragraph", "write"]:
        md = MdUtils(file_name="")
        result = getattr(md, method)(link)
        assert link in result
