# Contributing

Use Python 3.12 or newer. Install the `dev` and `gui` extras, run `ruff check .` and `pytest -q`, then run the GUI smoke and screenshot commands documented in `docs/ACCEPTANCE.md`. Keep the core independent of wxPython and network services. New dictionary writes must retain path, symlink, size, and preview safeguards. Do not run solver binaries or submit jobs from this application.
