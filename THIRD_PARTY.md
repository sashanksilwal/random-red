# Third-party material

The original project PDFs and proposal source are provided by the project team. This repository does not change their authorship or the instructor's ownership of the assignment text and feedback.

`data/idoft/` contains a byte-preserved snapshot from [TestingResearchIllinois/idoft](https://github.com/TestingResearchIllinois/idoft). `provenance.json` records the full revision and hashes. Attribute Wing Lam's International Dataset of Flaky Tests and the underlying iDFlakies work when using it.

The patches in `screening/patches/` and excerpts in the retained test output come from or adapt the following projects. Their original licenses and attribution continue to apply; no common replacement license is imposed on these materials:

- [Parso](https://github.com/davidhalter/parso): David Halter and contributors, MIT license. Production fixes are Bryan Forbes's PR 173 and Terseus's PR 176; the flaky-test cleanup comes from PR 195.
- [Observed](https://github.com/DanielSank/observed): Daniel Sank and contributors, MIT license. The test cleanup comes from PR 24.
- [ljson](https://github.com/daknuett/ljson): Daniel Knüttel and contributors, AGPL v3 as identified by its package metadata. Production fixes and the upstream source of cleanup are linked in `screening/cases.json`. The v2 cleanup is a local adaptation and preserves the assertions.
- [python-fs](https://github.com/chaosmail/python-fs): Christoph Koerner and contributors, MIT license. Historical production fixes and PR 9 are linked in `screening/cases.json`. The write reference patch isolates the relevant function from its larger upstream commit.

The unmodified [Humanizer](https://github.com/blader/humanizer) package is preserved in `.agents/skills/humanizer/`, including its MIT `LICENSE`. `UPSTREAM.json` pins commit `0ef9fe5bc3572734fd3ae6c448fe00a30cd5dcf0`. The project-specific paper-writing skill is a separate file and does not modify Humanizer.

Python and test dependencies are installed into local environments or Docker images. Their versions are recorded in the requirement files and per-run evidence. Raw cloned repositories and built images are not checked into this repository.
