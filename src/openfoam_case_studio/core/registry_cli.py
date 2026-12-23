"""Offline Registry v2 validation and evidence-gated render CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .registry import RegistryError, load_registry, migrate_legacy_file
from .render import (MissingEvidenceError, RenderResult, ValidationError,
                     render_allrun_fragment, render_cli_command, render_dictionary)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="openfoam-case-studio-registry",
                                     description="Offline Registry v2 validation and rendering")
    sub = parser.add_subparsers(dest="action", required=True)
    validate = sub.add_parser("validate", help="Verify pack manifests and optional legacy migration")
    validate.add_argument("--packs", default=None, help="Custom packs root")
    validate.add_argument("--legacy", default=None, help="Legacy command_catalog.json to migrate")
    validate.add_argument("--edition", default="esi")
    validate.add_argument("--release", default="v2312")

    dictionary = sub.add_parser("render-dictionary", help="Render an evidenced dictionary")
    _common(dictionary)
    dictionary.add_argument("--target", required=True)
    dictionary.add_argument("--value", action="append", default=[], metavar="KEY=VALUE")
    dictionary.add_argument("--include-header", action="store_true")
    dictionary.add_argument("--object", default=None)

    cli = sub.add_parser("render-cli", help="Render an evidenced CLI command")
    _common(cli)
    cli.add_argument("--command", required=True)
    cli.add_argument("--option", action="append", default=[], metavar="FLAG=VALUE")
    cli.add_argument("--flag", action="append", default=[], metavar="FLAG")
    cli.add_argument("--case", default=None)

    allrun = sub.add_parser("render-allrun", help="Render an evidenced Allrun fragment")
    _common(allrun)
    allrun.add_argument("--command", action="append", required=True, default=[])
    allrun.add_argument("--case", default=None)
    return parser


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--edition", required=True, choices=("esi", "foundation"))
    parser.add_argument("--release", required=True)
    parser.add_argument("--packs", default=None)
    parser.add_argument("--format", choices=("json", "text"), default="json")


def _parse_values(items: list[str], *, label: str) -> dict[str, str | None]:
    result: dict[str, str | None] = {}
    for item in items:
        if "=" in item:
            key, value = item.split("=", 1)
            if not key or value == "":
                raise ValueError(f"invalid {label}: {item!r}")
            result[key] = value
        else:
            result[item] = None
    return result


def _emit(result: RenderResult, fmt: str) -> None:
    if fmt == "json":
        print(json.dumps({"text": result.text, "entry_ids": list(result.entry_ids),
                          "provenance": list(result.provenance)}, ensure_ascii=False, indent=2))
    else:
        sys.stdout.write(result.text)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        registry = load_registry(args.packs)
        if args.action == "validate":
            legacy = None
            if args.legacy:
                migrated = migrate_legacy_file(args.legacy, edition=args.edition,
                                               release=args.release)
                legacy = {"file": Path(args.legacy).name, "entries": migrated["entry_count"]}
            print(json.dumps({
                "status": "PASS",
                "schema_version": 2,
                "packs": [{"pack_id": pack.pack_id, "entries": len(pack.entries),
                           "provenance_sources": len(pack.sources)} for pack in registry.packs],
                "legacy": legacy,
            }, ensure_ascii=False, indent=2))
            return 0
        if args.action == "render-dictionary":
            values = _parse_values(args.value, label="--value")
            result = render_dictionary(args.edition, args.release, args.target, values,
                                       registry, include_header=args.include_header,
                                       object_name=args.object)
        elif args.action == "render-cli":
            options = _parse_values(args.option, label="--option")
            for flag in args.flag:
                if flag in options:
                    raise ValueError(f"duplicate option {flag!r}")
                options[flag] = None
            result = render_cli_command(args.edition, args.release, args.command, registry,
                                        options=options, case_path=args.case)
        else:
            result = render_allrun_fragment(
                args.edition, args.release,
                [{"command": command} for command in args.command],
                registry, case_path=args.case)
        _emit(result, args.format)
        return 0
    except (RegistryError, MissingEvidenceError, ValidationError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
