"""Local OpenFOAM case workflow rules for the v2312-first studio."""

from __future__ import annotations

from .boundary import FIELD_DIMS as FIELD_DIMS
from .boundary import allowed_bc as allowed_bc
from .physics import required_fields_for as required_fields_for
from .selection import EDITIONS as EDITIONS
from .selection import MODES as MODES
from .selection import SOLVERS as SOLVERS
from .selection import Selection as Selection
from .selection import select as select

PLUGIN_ID = "org.hpcclient.openfoamcasestudio"
PLUGIN_VERSION = "0.4.0"
PLUGIN_BASE = "0.2.1"
OPENFOAM_EDITION = "OpenFOAM.com / ESI (OpenCFD)"
OPENFOAM_RELEASE = "v2312"
OPENFOAM_RELEASES = ("v2312",)
REQUIRES_APP = ">=1.5.9"
SCHEMA_VERSION = "w65r1"

