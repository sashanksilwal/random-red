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

The local inference pilot uses Qwen2.5-Coder 7B Instruct through Ollama. Model weights remain outside Git in ignored local storage; see the [model card](https://ollama.com/library/qwen2.5-coder:7b-instruct-q4_K_M) and its Apache 2.0 license. Candidate source excerpts in pilot evidence originate from the already-attributed ljson repository. The workflow figure is original; ACM papers influenced its visual structure and are credited in `docs/figure_design.md`.

The workflow and order-result plotting scripts include the typography, palette, and export baseline code from [academic-figure-skill](https://github.com/TingxiYu/academic-figure-skill), revision `1df9940dd01ac939f072b12fe28d6353b79b90f9`, under Apache 2.0. Its license is retained in `docs/licenses/academic-figure-skill-Apache-2.0.txt`; custom workflow geometry and semantic colors are project modifications. PaperBanana's design guidance is credited separately in `docs/figure_design.md`; its implementation code is not redistributed here.

The expanded cohort adds historical patches and candidate-source excerpts from:

- [mdutils](https://github.com/didix21/mdutils): Dídac Coll and contributors, MIT. Both Markdown reference fixes, the common TOC expectation correction, and local working-directory cleanup are identified in `screening/expanded_candidates.json`.
- [yamicache](https://github.com/mtik00/yamicache): Timothy McFadden and contributors, MIT. The cache-expiration reference fix is upstream; test cleanup is separately recorded.
- [engfmt](https://github.com/KenKundert/engfmt): Ken Kundert and contributors, GPL v3. The original license applies to redistributed source excerpts and modified candidate files; this repository does not relicense them.
- [Freezegun](https://github.com/spulec/freezegun): Steve Pulec and contributors, Apache 2.0. The reference repair and adapted module-state cleanup are separately recorded.

Byte-preserved licenses, revisions, source URLs, and SHA-256 hashes are in `screening/expanded_licenses.json` and `screening/licenses/`. Additional Parso fixes remain covered by the existing MIT attribution; their full upstream reference revisions are in the expanded manifest. Raw source clones remain local and ignored.

The five challenge patches use additional historical Parso, Freezegun, and ljson source under the licenses listed above. Their exact revisions and upstream references are in `screening/challenge_candidates.json`.
