"""Command line entry point for the Docker automation workflow."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Optional

from .client import AuthenticationError, SduiClient, SduiAPIError
from .config import AutomationConfig
from .exporters import export_absences, export_courses
from .normalizers import extract_absence_records, extract_course_participants

logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Fetch Sdui courses and absences and export them to CSV files.",
    )
    parser.add_argument(
        "--output",
        dest="output_dir",
        default=None,
        help="Output directory for generated files (overrides SDUI_OUTPUT_DIR).",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Verbosity of the console logging (default: INFO).",
    )
    parser.add_argument(
        "--dump",
        dest="dump_json",
        action="store_true",
        help="Store raw API responses next to the CSV exports for troubleshooting.",
    )
    return parser


def configure_logging(level: str) -> None:
    logging.basicConfig(level=getattr(logging, level), format="%(levelname)s %(name)s: %(message)s")


def run(output_override: Optional[str] = None, dump_json: bool = False) -> int:
    try:
        config = AutomationConfig.from_environment()
    except ValueError as exc:
        logger.error(str(exc))
        return 2

    if output_override:
        config.output_dir = Path(output_override)

    client = SduiClient(
        base_url=config.base_url,
        login_endpoint=config.login_endpoint,
        courses_endpoint=config.courses_endpoint,
        absences_endpoint=config.absences_endpoint,
        verify_ssl=config.verify_ssl,
    )

    logger.info("Authenticating against %s%s", config.base_url, config.login_endpoint)
    try:
        client.authenticate(config.username, config.password, config.school)
    except AuthenticationError as exc:
        logger.error("Authentication failed: %s", exc)
        return 3

    try:
        raw_courses = client.fetch_courses()
        raw_absences = client.fetch_absences()
    except SduiAPIError as exc:
        logger.error("API request failed: %s", exc)
        return 4

    participants = extract_course_participants(raw_courses)
    absence_records = extract_absence_records(raw_absences)

    courses_file = config.output_dir / "courses.csv"
    absences_dir = config.output_dir / "absences"

    course_result = export_courses(participants, courses_file)
    absence_result = export_absences(absence_records, absences_dir)

    logger.info("Wrote %s course rows to %s", course_result.written_rows, course_result.file_path)
    logger.info(
        "Wrote %s excused and %s unexcused absences to %s",
        absence_result.excused_rows,
        absence_result.unexcused_rows,
        absences_dir,
    )

    if dump_json:
        _dump_raw_json(config.output_dir / "courses_raw.json", raw_courses)
        _dump_raw_json(config.output_dir / "absences_raw.json", raw_absences)

    return 0


def _dump_raw_json(target: Path, payload: object) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_level)
    return run(output_override=args.output_dir, dump_json=args.dump_json)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
