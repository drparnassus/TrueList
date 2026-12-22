"""Catalog-driven CSV staging.

Schema failures reject the import before any canonical write. Extra columns
are retained. Blank rows are skipped and counted.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence

from app.contracts.enums import ErrorType, RuleAction, RuleSeverity
from app.contracts.field_catalog import FieldSpec, normalize_header
from app.contracts.types import Issue, RawRecordDraft, StagedImportResult


def _file_issue(message: str, details: dict[str, object] | None = None) -> Issue:
    return Issue(
        error_type=ErrorType.SCHEMA,
        field="_file",
        action=RuleAction.REJECT_IMPORT,
        severity=RuleSeverity.CRITICAL,
        message=message,
        details=details or {},
    )


def _rejected(
    filename: str,
    message: str,
    *,
    headers_normalized: tuple[str, ...] = (),
    extra_headers: tuple[str, ...] = (),
    missing_required_headers: tuple[str, ...] = (),
    duplicate_headers: tuple[str, ...] = (),
    details: dict[str, object] | None = None,
) -> StagedImportResult:
    return StagedImportResult(
        filename=filename,
        headers_normalized=headers_normalized,
        extra_headers=extra_headers,
        missing_required_headers=missing_required_headers,
        duplicate_headers=duplicate_headers,
        blank_rows_skipped=0,
        raw_records=[],
        file_issues=[_file_issue(message, details)],
        rejected=True,
    )


def _decode_csv(file_bytes: bytes) -> str:
    if file_bytes.startswith(b"\xef\xbb\xbf"):
        return file_bytes.decode("utf-8-sig")
    return file_bytes.decode("utf-8")


def _is_blank_row(values: Sequence[str | None]) -> bool:
    return all(value is None or str(value).strip() == "" for value in values)


class CsvImportStage:
    """Parse a CSV into immutable raw rows using the field catalog."""

    def stage(
        self,
        file_bytes: bytes,
        filename: str,
        catalog: Sequence[FieldSpec],
    ) -> StagedImportResult:
        if not file_bytes or not file_bytes.strip():
            return _rejected(filename, "Import file is empty.")

        try:
            text = _decode_csv(file_bytes)
        except UnicodeDecodeError:
            return _rejected(filename, "Import file is not readable as UTF-8 CSV.")

        if not text.strip():
            return _rejected(filename, "Import file is empty.")

        try:
            reader = csv.reader(io.StringIO(text))
            rows = list(reader)
        except csv.Error as exc:
            return _rejected(
                filename,
                "Import file is not readable CSV.",
                details={"error": str(exc)},
            )

        if not rows:
            return _rejected(filename, "Import file is empty.")

        raw_headers = rows[0]
        if not raw_headers or all(header.strip() == "" for header in raw_headers):
            return _rejected(filename, "Import file has no header row.")

        normalized_headers = tuple(normalize_header(header) for header in raw_headers)
        seen: dict[str, int] = {}
        duplicate_headers: list[str] = []
        for header in normalized_headers:
            if header == "":
                continue
            seen[header] = seen.get(header, 0) + 1
            if seen[header] == 2:
                duplicate_headers.append(header)
        if duplicate_headers:
            return _rejected(
                filename,
                "Import file has duplicate headers.",
                headers_normalized=normalized_headers,
                duplicate_headers=tuple(duplicate_headers),
            )

        catalog_by_header = {normalize_header(field.name): field.name for field in catalog}
        required_headers = tuple(
            field.name for field in catalog if field.required_header
        )
        present_catalog = {
            catalog_by_header[header]
            for header in normalized_headers
            if header in catalog_by_header
        }
        missing_required = tuple(
            name for name in required_headers if name not in present_catalog
        )
        extra_headers = tuple(
            header
            for header in normalized_headers
            if header and header not in catalog_by_header
        )
        if missing_required:
            return _rejected(
                filename,
                "Import file is missing required headers.",
                headers_normalized=normalized_headers,
                extra_headers=extra_headers,
                missing_required_headers=missing_required,
            )

        catalog_names = tuple(field.name for field in catalog)
        raw_records: list[RawRecordDraft] = []
        blank_rows_skipped = 0
        for index, row in enumerate(rows[1:], start=1):
            padded = list(row) + [""] * max(0, len(raw_headers) - len(row))
            cells = padded[: len(raw_headers)]
            if _is_blank_row(cells):
                blank_rows_skipped += 1
                continue

            raw_values: dict[str, str | None] = {name: None for name in catalog_names}
            extra_columns: dict[str, str | None] = {}
            for header, cell in zip(normalized_headers, cells, strict=True):
                value = cell if cell != "" else None
                if header in catalog_by_header:
                    raw_values[catalog_by_header[header]] = value
                elif header:
                    extra_columns[header] = value

            raw_records.append(
                RawRecordDraft(
                    row_number=index,
                    raw_values=raw_values,
                    extra_columns=extra_columns,
                    is_blank=False,
                )
            )

        return StagedImportResult(
            filename=filename,
            headers_normalized=normalized_headers,
            extra_headers=extra_headers,
            missing_required_headers=(),
            duplicate_headers=(),
            blank_rows_skipped=blank_rows_skipped,
            raw_records=raw_records,
            file_issues=[],
            rejected=False,
        )
