def test_issue(monkeypatch):
    import yamicache.yamicache as module
    now = [1000.0]
    monkeypatch.setattr(module.time, "time", lambda: now[0])
    cache = module.Cache(default_timeout=1, gc_thread_wait=0)
    @cache.cached()
    def value():
        return 42
    assert value() == 42
    now[0] += 2
    assert value() == 42
