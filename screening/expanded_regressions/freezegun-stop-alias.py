def test_issue():
    import time
    from freezegun import freeze_time
    freezer = freeze_time("2012-01-14")
    freezer.start()
    captured_time = time.time
    freezer.stop()
    assert isinstance(captured_time(), float)
