"""CLI entry point for case linting."""

from __future__ import annotations

from .core.lint import main

__all__ = ["main"]


if __name__ == "__main__":
    raise SystemExit(main())
