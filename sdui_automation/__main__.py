"""Allow running ``python -m sdui_automation``."""

from .cli import main

if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
