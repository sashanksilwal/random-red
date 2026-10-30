def test_construct_slapdash_memory_table():
    from ljson.slapdash.mem import Table
    from ljson.slapdash.generic import SlapdashHeader
    table = Table(SlapdashHeader({}), [{"name": "example"}])
    assert table.documents == [{"name": "example"}]
    assert table.document_count == 1
