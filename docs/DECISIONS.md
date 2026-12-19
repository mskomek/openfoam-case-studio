# Decisions

- wxPython is an optional `gui` extra. The core and CLI remain usable without wx.
- The standalone profile targets OpenFOAM.com / ESI v2312. Release handling is isolated behind `core/openfoam_core/release_support.py` for future profiles.
- Job script generation is retained as a local draft operation. SSH, SFTP, remote access, solver execution, and job submission are excluded from the standalone app.
- The plugin exporter uses Plugin API v1 declarative `lint-rules` and `job-template` capabilities. The repository validator trusts only the ANSYS engine for API v2 executable plugins, so a second executable engine would fail the existing validation policy. The existing OpenFOAM plugin IDs are retained.
- The v2312 inventory and source behavior are ported with attribution. Site-specific execution and remote transfer evidence remains outside the standalone scope.

- The site-specific Slurm template and module defaults in the upstream payload were replaced with a generic review-only draft. The standalone release has no cluster configuration, and the job-script editor asks users to provide their local module name.
