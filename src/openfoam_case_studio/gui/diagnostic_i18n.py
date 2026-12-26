"""Localized display formatting for generated linter messages and suggested fixes (G8)."""

from __future__ import annotations

import re

from . import i18n

EXACT_MESSAGE_KEYS: dict[str, str] = {
    "unexpected block open": "diag_msg.parse_unexpected_block",
    "Local Windows drive or backslash path in case content; use case-relative paths.": "diag_msg.path_windows",
    "controlDict uses 'application', which is ESI syntax; Foundation uses 'solver'.": "diag_msg.dist_app_in_foundation",
    "controlDict uses 'solver', which is Foundation syntax; ESI uses 'application'.": "diag_msg.dist_solver_in_esi",
    "ESI controlDict does not use the Foundation foamRun module selector.": "diag_msg.dist_foamrun_module",
    "ESI controlDict does not use the Foundation foamRun selector.": "diag_msg.dist_foamrun_selector",
    "Foundation-only property file keyword found in an ESI case.": "diag_msg.dist_foundation_prop_kw",
    "ESI transportModel keyword found in a Foundation case; use momentumTransport/physicalProperties.": "diag_msg.dist_transport_model",
    "ESI constant/turbulenceProperties found in a Foundation case; use constant/momentumTransport.": "diag_msg.dist_turb_in_foundation",
    "Foundation constant/momentumTransport found in an ESI case; use constant/turbulenceProperties.": "diag_msg.dist_mom_in_esi",
    "Foundation constant/physicalProperties found in an ESI case; use constant/transportProperties.": "diag_msg.dist_phys_in_esi",
    "Foundation fvModels block found in an ESI case; ESI uses constant/fvOptions.": "diag_msg.dist_fvmodels_in_esi",
    "ESI fvOptions block found in a Foundation case; Foundation uses fvModels/fvConstraints.": "diag_msg.dist_fvoptions_in_foundation",
    "Include path escapes the case directory.": "diag_msg.sec_include_escape",
    "fvSolution has no solver or algorithm block.": "diag_msg.fvsol_no_block",
    "fvSolution 'solvers' block defines no field entries.": "diag_msg.fvsol_empty_solvers",
    "fvSolution has no documented SIMPLE, PIMPLE or PISO block.": "diag_msg.fvsol_no_algo",
    "decomposeParDict 'numberOfSubdomains' must be a positive integer.": "diag_msg.decomp_subdomains_pos",
    "Input path does not exist.": "diag_msg.input_missing",
}

PATTERN_MESSAGE_KEYS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^entry '(?P<key>.+)' missing terminating ';'$"), "diag_msg.parse_missing_semi"),
    (re.compile(r"^Include path escapes or is absolute: (?P<raw>.+)$"), "diag_msg.path_include_escape"),
    (re.compile(r"^Referenced file has spaces or non-ASCII characters: (?P<raw>.+)$"), "diag_msg.path_non_ascii"),
    (re.compile(r"^'(?P<name>.+)' introduced in (?P<edition>\S+) (?P<ver>\S+); not applicable to (?P<edition2>\S+) (?P<release>\S+)\.$"), "diag_msg.ver_introduced"),
    (re.compile(r"^'(?P<name>.+)' replaced in (?P<edition>\S+) (?P<ver>\S+); not applicable to (?P<edition2>\S+) (?P<release>\S+)\.$"), "diag_msg.ver_replaced"),
    (re.compile(r"^Executable directive (?P<token>\S+) is not evaluated by static lint\.$"), "diag_msg.sec_exec_directive"),
    (re.compile(r"^controlDict is missing '(?P<key>.+)'\.$"), "diag_msg.ctrl_missing"),
    (re.compile(r"^Solver '(?P<app>.+)' is outside the v2312 static profile\.$"), "diag_msg.solver_outside_v2312"),
    (re.compile(r"^fvSchemes is missing '(?P<key>.+)'\.$"), "diag_msg.fvschemes_missing"),
    (re.compile(r"^blockMeshDict is missing '(?P<key>.+)'\.$"), "diag_msg.blockmesh_missing"),
    (re.compile(r"^Field '(?P<name>.+)' dimensions differ from the v2312 reference\.$"), "diag_msg.field_dims_differ"),
    (re.compile(r"^Field '(?P<name>.+)' has an unreadable dimensions entry\.$"), "diag_msg.field_dims_unreadable"),
    (re.compile(r"^Field '(?P<name>.+)' has no boundaryField block\.$"), "diag_msg.field_no_bc"),
    (re.compile(r"^Cannot read dictionary: (?P<exc>.+)$"), "diag_msg.cannot_read"),
    (re.compile(r"^Case is missing '(?P<required>.+)'\.$"), "diag_msg.case_missing"),
    (re.compile(r"^controlDict selects (?P<solver>\S+), but initial field 0/(?P<field>.+) is missing\.$"), "diag_msg.cross_missing_field"),
    (re.compile(r"^controlDict selects (?P<solver>\S+), but (?P<turb_rel>.+) is missing\.$"), "diag_msg.cross_missing_turb"),
    (re.compile(r"^Field '(?P<rel>.+)' uses patch '(?P<name>.+)' not in the mesh boundary\.$"), "diag_msg.patch_unknown"),
    (re.compile(r"^Field '(?P<rel>.+)' has no boundary condition for mesh patch '(?P<name>.+)'\.$"), "diag_msg.patch_missing_bc"),
    (re.compile(r"^controlDict '(?P<key>.+)' value '(?P<value>.+)' is outside documented choices \((?P<choices>.+)\)\.$"), "diag_msg.ctrl_bad_choice"),
    (re.compile(r"^controlDict '(?P<key>.+)' must be a positive number\.$"), "diag_msg.ctrl_positive"),
    (re.compile(r"^ddtSchemes default '(?P<default>.+)' is outside the documented examples \((?P<choices>.+)\)\.$"), "diag_msg.ddt_outside"),
    (re.compile(r"^fvSolution solver '(?P<name>.+)' is outside the documented example profile \((?P<choices>.+)\)\.$"), "diag_msg.fvsol_solver_outside"),
    (re.compile(r"^decomposeParDict method '(?P<method>.+)' is not documented for (?P<edition>\S+) \((?P<methods>.+)\)\.$"), "diag_msg.decomp_bad_method"),
    (re.compile(r"^decomposeParDict (?P<heading>\S+) n \((?P<numbers>.+)\) multiplies to (?P<product>-?\d+), not numberOfSubdomains (?P<ranks>\d+)\.$"), "diag_msg.decomp_product"),
    (re.compile(r"^Allrun requests (?P<requested>\d+) MPI ranks but system/decomposeParDict sets numberOfSubdomains (?P<ranks>\d+)\.$"), "diag_msg.allrun_ranks"),
    (re.compile(r"^'(?P<rel>.+)' is a (?P<other>\S+) file in a (?P<edition>\S+) case\.$"), "diag_msg.edition_foreign_file"),
    (re.compile(r"^fvSchemes ddtSchemes default '(?P<default>.+)' does not match the documented '(?P<expected>.+)' time scheme for this solver\.$"), "diag_msg.ddt_regime_mismatch"),
)

EXACT_FIX_KEYS: dict[str, str] = {
    "Review the directive manually and keep it disabled while editing.": "diag_fix.sec_exec_directive",
    "Use a relative include within the case.": "diag_fix.sec_include_escape",
    "Use relative, ASCII paths without spaces inside the case folder.": "diag_fix.path_ascii",
    "Use a documented ddt scheme or verify it against your release.": "diag_fix.ddt_documented",
    "Add a solvers entry for each solved field.": "diag_fix.fvsol_add_entry",
    "Check this solver name against the exact OpenFOAM release.": "diag_fix.fvsol_check_solver",
    "Add the algorithm block required by the solver.": "diag_fix.fvsol_add_algo",
    "Set numberOfSubdomains to a positive integer.": "diag_fix.decomp_subdomains_pos",
    "Choose a documented decomposition method.": "diag_fix.decomp_method",
    "Match the coefficient product to numberOfSubdomains.": "diag_fix.decomp_product",
    "Use the same rank count in Allrun and decomposeParDict.": "diag_fix.allrun_ranks",
}

PATTERN_FIX_KEYS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^Add a valid (?P<key>.+) entry\.$"), "diag_fix.ctrl_add_entry"),
    (re.compile(r"^Review the (?P<key>.+) scheme for the selected solver\.$"), "diag_fix.fvschemes_review"),
    (re.compile(r"^Create 0/(?P<field>.+) or revise the solver setup\.$"), "diag_fix.cross_create_field"),
    (re.compile(r"^Create (?P<turb_rel>.+) or choose a laminar setup\.$"), "diag_fix.cross_create_turb"),
    (re.compile(r"^Define patch '(?P<name>.+)' in the mesh or remove it from (?P<rel>.+)\.$"), "diag_fix.patch_define_or_remove"),
    (re.compile(r"^Add a '(?P<name>.+)' entry to boundaryField in (?P<rel>.+)\.$"), "diag_fix.patch_add_bc"),
    (re.compile(r"^Choose a documented '(?P<key>.+)' value\.$"), "diag_fix.ctrl_choose_documented"),
    (re.compile(r"^Set '(?P<key>.+)' to a positive value\.$"), "diag_fix.ctrl_set_positive"),
    (re.compile(r"^Use '(?P<key>.+)' with an ESI solver\.$"), "diag_fix.ctrl_use_esi_key"),
    (re.compile(r"^Use the (?P<edition>\S+) property/turbulence dictionaries consistently\.$"), "diag_fix.edition_consistent"),
    (re.compile(r"^Set ddtSchemes default to (?P<expected>.+) or choose a matching solver\.$"), "diag_fix.ddt_set_expected"),
)


def _localize(text: str, exact: dict[str, str],
              patterns: tuple[tuple[re.Pattern[str], str], ...]) -> str:
    if not text or i18n.language() == "en":
        return text
    if text in exact:
        return i18n.text(exact[text])
    for regex, key in patterns:
        match = regex.match(text)
        if match:
            return i18n.text(key).format(**match.groupdict())
    return text


def localize_message(message: str) -> str:
    """Return a localized diagnostic message for the active GUI language."""
    return _localize(message, EXACT_MESSAGE_KEYS, PATTERN_MESSAGE_KEYS)


def localize_fix(fix: str) -> str:
    """Return a localized suggested fix for the active GUI language."""
    return _localize(fix, EXACT_FIX_KEYS, PATTERN_FIX_KEYS)


__all__ = ["localize_fix", "localize_message"]
