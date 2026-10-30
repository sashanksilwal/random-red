import fs

def test_write_honors_requested_encoding(tmp_path):
    for encoding, content in [("utf-8", "caf\u00e9"), ("utf-16", "hello"), ("latin-1", "caf\u00e9")]:
        path = tmp_path / "content.txt"
        fs.write(str(path), content, encoding=encoding)
        assert path.read_bytes() == content.encode(encoding)
