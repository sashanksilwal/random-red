"""Record pytest outcomes without altering execution or reported results."""
import json
import os


def pytest_runtest_logreport(report):
    with open(os.environ["RR_SCREENING_EVENTS"], "a") as stream:
        stream.write(json.dumps({"nodeid": report.nodeid, "when": report.when,
                                 "outcome": report.outcome,
                                 "duration": report.duration}) + "\n")
