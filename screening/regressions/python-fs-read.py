import fs

def test_read_decodes_file_content(tmp_path):
    for encoding, content in [("utf-8", "caf\u00e9"), ("utf-16", "hello"), ("latin-1", "caf\u00e9")]:
        path = tmp_path / "content.txt"
        path.write_bytes(content.encode(encoding))
        assert fs.read(str(path), encoding=encoding) == content
