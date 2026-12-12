import asyncio
import time

from freezegun import freeze_time


def test_event_loop_clock_advances_while_application_clock_is_frozen():
    loop = asyncio.new_event_loop()
    try:
        baseline = loop.time()
        original_method = type(loop).time
        with freeze_time('1970-01-02'):
            assert time.time() == 86400
            assert loop.time() >= baseline
            start = loop.time()
            time.sleep(0.005)
            assert loop.time() > start
            fired = []
            loop.call_later(0.001, lambda: fired.append(time.time()))
            loop.run_until_complete(asyncio.sleep(0.005))
            assert fired == [86400]
        assert type(loop).time is original_method
        assert loop.time() >= baseline
    finally:
        loop.close()
