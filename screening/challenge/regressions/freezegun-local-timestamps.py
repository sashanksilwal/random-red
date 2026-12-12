import datetime
import os
import time
from unittest.mock import patch

from freezegun import freeze_time


def test_frozen_timestamp_round_trip_under_non_utc_host_timezone():
    try:
        with patch.dict(os.environ, {'TZ': 'UTC-2'}):
            time.tzset()
            with freeze_time('2020-02-03 04:05:06'):
                seconds = time.time()
                now = datetime.datetime.now()
                assert datetime.datetime.fromtimestamp(seconds) == now
                assert now.timestamp() == seconds
                offset = datetime.timezone(datetime.timedelta(hours=-5))
                assert datetime.datetime.fromtimestamp(seconds, offset).timestamp() == seconds
    finally:
        time.tzset()
