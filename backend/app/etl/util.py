"""Utility functions for ETL processes.

This module contains helper functions for parsing dates, normalising
units and reading CSV files in a tolerant way.  They are used by
importers such as the MacroFactor CSV loader.
"""

from __future__ import annotations

import csv
import io
import re
from datetime import datetime, date
from typing import Dict, Iterable, Iterator, Optional


def parse_date(date_str: str, tz: Optional[str] = None) -> date:
    """Parse a date string into a date object.

    Accepts common formats including MM/DD/YYYY, M/D/YY, YYYY-MM-DD and
    variations.  If a timezone name is provided (e.g., 'America/Chicago'),
    it is ignored for now but may be used in future to adjust for
    timezone differences.  Only the date component is returned.

    :param date_str: The date string to parse.
    :param tz: Optional timezone name (unused).
    :raises ValueError: If the date cannot be parsed.
    :return: A date instance corresponding to the input string.
    """
    s = date_str.strip()
    # Remove ordinal suffixes (e.g. '1st', '2nd') if present
    s = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", s, flags=re.IGNORECASE)
    # Try a sequence of known formats
    fmts = [
        "%m/%d/%Y",
        "%m/%d/%y",
        "%m-%d-%Y",
        "%Y-%m-%d",
        "%Y/%m/%d",
    ]
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.date()
        except ValueError:
            continue
    # Try ISO format without delimiters (YYYYMMDD)
    if re.fullmatch(r"\d{8}", s):
        dt = datetime.strptime(s, "%Y%m%d")
        return dt.date()
    raise ValueError(f"Unrecognised date format: {date_str}")


def normalize_weight(weight: str | float | int, unit: Optional[str] = None) -> float:
    """Convert a weight measurement to kilograms.

    If the unit indicates pounds (e.g. 'lb', 'lbs', 'pound'), the value
    is multiplied by 0.45359237.  Otherwise the value is returned as
    kilograms.  The input may be a string or numeric type; empty strings
    are treated as 0.

    :param weight: The weight value to convert.
    :param unit: The unit of measure; defaults to kilogram if not
      specified.
    :return: The weight in kilograms.
    """
    if weight is None or (isinstance(weight, str) and weight.strip() == ""):
        return 0.0
    try:
        w = float(weight)
    except (TypeError, ValueError):
        raise ValueError(f"Invalid weight value: {weight}")
    u = (unit or "kg").strip().lower()
    if u in {"lb", "lbs", "pound", "pounds"}:
        return w * 0.45359237
    return w  # assume already kilograms


def sniff_csv_delimiter(sample: str) -> str:
    """Detect the delimiter used in a CSV sample.

    Uses csv.Sniffer to guess the delimiter; falls back to comma if
    detection fails.

    :param sample: A string containing a portion of the CSV file.
    :return: The detected delimiter character.
    """
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=[",", ";", "\t", "|"])
        return dialect.delimiter
    except csv.Error:
        return ","


def safe_csv_reader(path: str, delimiter: Optional[str] = None) -> Iterator[Dict[str, str]]:
    """Return a generator over rows in a CSV file.

    This helper opens the file with UTF‑8 BOM handling and uses a
    csv.DictReader with either a provided delimiter or one detected via
    sniffing.  It yields each row as a dictionary mapping column names to
    strings.

    :param path: Path to the CSV file.
    :param delimiter: Optional delimiter; if not provided the delimiter
      will be guessed from the first 1024 bytes.
    :return: An iterator over dictionaries for each row.
    """
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        # Read a small sample to detect delimiter if not provided
        sample = f.read(1024)
        f.seek(0)
        delim = delimiter or sniff_csv_delimiter(sample)
        reader = csv.DictReader(f, delimiter=delim)
        for row in reader:
            yield {k.strip(): v.strip() for k, v in row.items() if k is not None}