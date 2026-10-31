def test_issue():
    from mdutils.mdutils import MdUtils
    link = "[documentation](https://example.com/" + "a" * 150 + ")"
    for method in ["new_line", "new_paragraph", "write"]:
        md = MdUtils(file_name="")
        result = getattr(md, method)(link)
        assert link in result
