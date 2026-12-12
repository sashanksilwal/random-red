from io import StringIO

import pytest

from ljson.base import disk, generic, mem
from ljson.slapdash import disk as slapdash_disk, generic as slapdash_generic, mem as slapdash_mem
from test.data import data, data_slapdash, header_descriptor


@pytest.mark.parametrize('writer, reader, header, rows', [
    (mem.Table, disk.Table, generic.Header(header_descriptor), data),
    (slapdash_mem.Table, slapdash_disk.Table, slapdash_generic.SlapdashHeader({}), data_slapdash),
])
def test_disk_iterator_stops_after_trailing_blank_lines(writer, reader, header, rows):
    file = StringIO()
    writer(header, rows).save(file)
    file.write('\n  \t\n')
    file.seek(0)
    table = reader.from_file(file)
    position = file.tell()
    assert list(table) == rows
    assert file.tell() == position
    assert list(table) == rows
