"""Load existing dictionary values into Case Setup forms and patch only edited entries (HO1)."""

from __future__ import annotations

import re

STEPS = (
    ("workflow.geometry", "system/blockMeshDict"),
    ("workflow.physics", "constant/transportProperties"),
    ("workflow.boundary", "0/U"),
    ("workflow.numerics", "system/fvSchemes"),
    ("workflow.solver", "system/controlDict"),
    ("workflow.post", "system/functions"),
    ("workflow.job", "Allrun"),
)

FORM_FIELDS = (
    (("form.length_x", "1"), ("form.length_y", "1"), ("form.length_z", "1"),
     ("form.cells_x", "10"), ("form.cells_y", "10"), ("form.cells_z", "10")),
    (("form.transport_model", "Newtonian"), ("form.viscosity", "1e-05")),
    (("form.patch_name", "inlet"), ("form.velocity", "(1 0 0)")),
    (("form.time_scheme", "Euler"),),
    (("form.solver", "simpleFoam"), ("form.end_time", "1000"),
     ("form.delta_t", "1"), ("form.write_interval", "100")),
    (("form.function_name", "sample"), ("form.function_type", "probes")),
    (("form.solver", "simpleFoam"), ("form.module", ""),
     ("form.ranks", "1"), ("form.walltime_min", "60")),
)


def _sub_once(text: str, pattern: str, replacement: str) -> str:
    return re.sub(pattern, lambda match: match.expand(replacement), text, count=1)


def _lit(value: str) -> str:
    """Escape a literal value used inside a regex replacement template."""
    return value.replace("\\", "\\\\")


def _span_for(text: str, open_index: int, opening: str, closing: str) -> int:
    """Return the index just past the matching closing delimiter, or len(text)."""
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == opening:
            depth += 1
        elif text[index] == closing:
            depth -= 1
            if depth == 0:
                return index + 1
    return len(text)


def _block_span(text: str, brace_index: int) -> int:
    return _span_for(text, brace_index, "{", "}")


def _replace_point_axis(text: str, axis: str, new: str) -> str:
    """Update one coordinate across the eight hex-block vertices without reformatting."""
    match = re.search(r"\b(?:vertices|points)\s*\(", text)
    if match is None:
        return text
    start = match.end() - 1
    end = _span_for(text, start, "(", ")")
    affected = {"x": {1, 2, 5, 6}, "y": {2, 3, 6, 7}, "z": {4, 5, 6, 7}}.get(axis)
    if affected is None:
        return text
    counter = 0

    def replace_triple(triple: re.Match[str]) -> str:
        nonlocal counter
        index = counter
        counter += 1
        if index not in affected:
            return triple.group(0)
        group = {"x": 1, "y": 2, "z": 3}[axis]
        return triple.group(0)[:triple.start(group) - triple.start()] + new + \
            triple.group(0)[triple.end(group) - triple.start():]

    body = re.sub(r"\(\s*(\S+)\s+(\S+)\s+(\S+)\s*\)", replace_triple, text[start:end])
    return text[:start] + body + text[end:]


def _first_block(text: str, heading: str) -> tuple[int, int] | None:
    match = re.search(rf"\b{re.escape(heading)}\s*\{{", text)
    if match is None:
        return None
    start = match.end() - 1
    return start, _block_span(text, start)


def _sub_in_block(text: str, heading: str, pattern: str, replacement: str) -> str:
    span = _first_block(text, heading)
    if span is None:
        return text
    start, end = span
    body = _sub_once(text[start:end], pattern, replacement)
    return text[:start] + body + text[end:]


def _points(text: str) -> tuple[str, str, str] | None:
    match = re.search(r"\b(?:vertices|points)\s*\(", text)
    if match is None:
        return None
    coords = re.findall(r"\(\s*(\S+)\s+(\S+)\s+(\S+)\s*\)", text[match.end():])
    if len(coords) < 7:
        return None
    return coords[1][0], coords[2][1], coords[4][2]


def _cells(text: str) -> tuple[str, str, str] | None:
    match = re.search(r"\(\s*(\d+)\s+(\d+)\s+(\d+)\s*\)\s*simpleGrading", text)
    return match.groups() if match else None


def _first_patch(text: str) -> str:
    span = _first_block(text, "boundaryField")
    if span is None:
        return ""
    match = re.search(r"([A-Za-z0-9_][A-Za-z0-9_.+-]*)\s*\{", text[span[0]:span[1]])
    return match.group(1) if match else ""


def load_form_values(index: int, text: str) -> dict[str, str]:
    """Read existing values for a step; missing keys keep the documented form defaults."""
    values = dict(FORM_FIELDS[index])
    if not text:
        return values
    if index == 0:
        sizes = _points(text)
        if sizes:
            for axis, value in zip("xyz", sizes):
                values[f"form.length_{axis}"] = value
        cells = _cells(text)
        if cells:
            for axis, value in zip("xyz", cells):
                values[f"form.cells_{axis}"] = value
    elif index == 1:
        match = re.search(r"(?m)^\s*transportModel\s+(\S+)\s*;", text)
        if match:
            values["form.transport_model"] = match.group(1)
        match = re.search(r"(?m)^\s*nu\s+\[[^\]]*\]\s+(\S+)\s*;", text)
        if match:
            values["form.viscosity"] = match.group(1)
    elif index == 2:
        patch = _first_patch(text)
        span = _first_block(text, "boundaryField")
        if patch and span is not None:
            match = re.search(r"value\s+uniform\s+\(([^)]*)\)", text[span[0]:span[1]])
            values["form.patch_name"] = patch
            if match:
                values["form.velocity"] = f"({match.group(1).strip()})"
    elif index == 3:
        span = _first_block(text, "ddtSchemes")
        if span is not None:
            match = re.search(r"\bdefault\s+(\S+)\s*;", text[span[0]:span[1]])
            if match:
                values["form.time_scheme"] = match.group(1)
    elif index == 4:
        for key, pattern in (("form.solver", r"application\s+(\S+)\s*;"),
                             ("form.end_time", r"endTime\s+(\S+)\s*;"),
                             ("form.delta_t", r"deltaT\s+(\S+)\s*;"),
                             ("form.write_interval", r"writeInterval\s+(\S+)\s*;")):
            match = re.search(pattern, text)
            if match:
                values[key] = match.group(1).strip('"')
    elif index == 5:
        span = _first_block(text, "functions")
        if span is not None:
            match = re.search(r"([A-Za-z0-9_][A-Za-z0-9_.+-]*)\s*\{", text[span[0]:span[1]])
            if match:
                values["form.function_name"] = match.group(1)
            match = re.search(r"\btype\s+(\S+)\s*;", text[span[0]:span[1]])
            if match:
                values["form.function_type"] = match.group(1)
    elif index == 6:
        for key, pattern in (("form.solver", r"(?m)^# solver:\s*(\S+)"),
                             ("form.module", r"(?m)^module load\s+(\S+)"),
                             ("form.ranks", r"(?m)^# ranks:\s*(\d+)"),
                             ("form.walltime_min", r"--time\s+(\d+)")):
            match = re.search(pattern, text)
            if match:
                values[key] = match.group(1)
        if "form.ranks" in values and values["form.ranks"] == "1":
            match = re.search(r"(?m)^mpirun\s+-np\s+(\d+)", text)
            if match:
                values["form.ranks"] = match.group(1)
    return values


def _replace_entry(index: int, text: str, key: str, new: str, loaded: dict[str, str]) -> str:
    old = loaded.get(key, "")
    if index == 0:
        if key.startswith("form.length_"):
            return _replace_point_axis(text, key[-1], new)
        if key.startswith("form.cells_"):
            cells = _cells(text)
            if cells is None:
                return text
            values = list(cells)
            values["xyz".index(key[-1])] = new
            return _sub_once(text, r"\(\s*\d+\s+\d+\s+\d+\s*\)\s*simpleGrading",
                             f"({' '.join(values)}) simpleGrading")
    elif index == 1:
        if key == "form.transport_model":
            return _sub_once(text, r"(?m)^(\s*transportModel\s+)\S+(\s*;)",
                             rf"\g<1>{_lit(new)}\g<2>")
        if key == "form.viscosity":
            return _sub_once(text, r"(?m)^(\s*nu\s+\[[^\]]*\]\s+)\S+(\s*;)",
                             rf"\g<1>{_lit(new)}\g<2>")
    elif index == 2:
        span = _first_block(text, "boundaryField")
        if span is None:
            return text
        start, end = span
        if key == "form.patch_name" and old:
            body = _sub_once(text[start:end], rf"\b{re.escape(old)}\b(\s*\{{)",
                             rf"{_lit(new)}\g<1>")
            return text[:start] + body + text[end:]
        if key == "form.velocity":
            body = _sub_once(text[start:end], r"(value\s+uniform\s+)\([^)]*\)",
                             rf"\g<1>{_lit(new)}")
            return text[:start] + body + text[end:]
    elif index == 3 and key == "form.time_scheme":
        return _sub_in_block(text, "ddtSchemes", r"(\bdefault\s+)\S+(\s*;)",
                             rf"\g<1>{_lit(new)}\g<2>")
    elif index == 4:
        pattern = {"form.solver": r"(\bapplication\s+)\S+(\s*;)",
                   "form.end_time": r"(\bendTime\s+)\S+(\s*;)",
                   "form.delta_t": r"(\bdeltaT\s+)\S+(\s*;)",
                   "form.write_interval": r"(\bwriteInterval\s+)\S+(\s*;)"}.get(key)
        if pattern:
            return _sub_once(text, pattern, rf"\g<1>{_lit(new)}\g<2>")
    elif index == 5:
        span = _first_block(text, "functions")
        if span is None:
            return text
        start, end = span
        if key == "form.function_name" and old:
            body = _sub_once(text[start:end], rf"\b{re.escape(old)}\b(\s*\{{)",
                             rf"{_lit(new)}\g<1>")
            return text[:start] + body + text[end:]
        if key == "form.function_type":
            body = _sub_once(text[start:end], r"(\btype\s+)\S+(\s*;)",
                             rf"\g<1>{_lit(new)}\g<2>")
            return text[:start] + body + text[end:]
    elif index == 6:
        if key == "form.solver":
            text = _sub_once(text, r"(?m)^(# solver:\s*)\S+", rf"\g<1>{_lit(new)}")
            text = _sub_once(text, r"(?m)^(mpirun -np \d+\s+)\S+(\s+-parallel)",
                             rf"\g<1>{_lit(new)}\g<2>")
            lines = text.splitlines(keepends=True)
            if lines and lines[-1].strip() == old:
                lines[-1] = lines[-1].replace(old, new, 1)
                return "".join(lines)
            return text
        if key == "form.module":
            if not new:
                return re.sub(r"(?m)^module load\s+\S+\s*$",
                              "# TODO: module load <SITE_APPROVED_OPENFOAM_MODULE>", text)
            return _sub_once(text, r"(?m)^(module load\s+)\S+", rf"\g<1>{_lit(new)}")
        if key == "form.ranks":
            text = _sub_once(text, r"(?m)^(# ranks:\s*)\d+", rf"\g<1>{_lit(new)}")
            return _sub_once(text, r"(?m)^(mpirun -np\s+)\d+", rf"\g<1>{_lit(new)}")
    return text


def apply_form_values(index: int, original: str, values: dict[str, str],
                      loaded: dict[str, str]) -> str:
    """Apply only changed form entries, leaving comments, other patches and keys intact."""
    result = original
    for key, new in values.items():
        if key not in loaded or new == loaded[key]:
            continue
        result = _replace_entry(index, result, key, new, loaded)
    return result
