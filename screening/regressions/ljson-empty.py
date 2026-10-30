def test_empty_slapdash_memory_table():
    from ljson.slapdash.mem import Table
    table = Table.empty()
    assert isinstance(table, Table)
    assert table.documents == []
    assert table.document_count == 0
