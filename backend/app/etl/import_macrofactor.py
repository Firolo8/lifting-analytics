"""Import MacroFactor CSV exports into the database.

This script reads weight and nutrition logs exported from the MacroFactor
mobile app (or any CSV with similar columns) and inserts or updates
entries in the ``bodyweight_entries`` and ``nutrition_entries`` tables.

It supports an optional JSON mapping file to customise column names and
has a ``--dry-run`` mode that prints a summary of the changes without
touching the database.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from .util import parse_date, normalize_weight, safe_csv_reader


# Default field mapping for CSV columns.  Users may supply a JSON file
# with custom names to override these keys.  The keys of this mapping
# correspond to the internal model fields and values correspond to the
# expected column names in the CSV files.
DEFAULT_MAPPING: Dict[str, str] = {
    "date": "date",
    "weight": "weight",
    "unit": "unit",
    "calories": "calories",
    "protein_g": "protein_g",
    "carbs_g": "carbs_g",
    "fat_g": "fat_g",
}


def load_mapping(map_json_path: Optional[str]) -> Dict[str, str]:
    """Load a JSON file specifying column name overrides.

    The JSON file should contain a flat dictionary where each key is
    one of ``DEFAULT_MAPPING``'s keys (e.g., 'weight', 'calories') and
    the value is the corresponding column name in the CSV file.  Any
    unspecified keys fall back to the defaults.

    :param map_json_path: Path to a JSON file or None.
    :return: A dictionary mapping internal field names to CSV column
      names.
    """
    mapping = dict(DEFAULT_MAPPING)
    if map_json_path:
        with open(map_json_path, "r", encoding="utf-8") as f:
            try:
                overrides = json.load(f)
                if not isinstance(overrides, dict):
                    raise ValueError("Mapping file must contain a JSON object")
                for k, v in overrides.items():
                    if k in mapping and isinstance(v, str):
                        mapping[k] = v
            except json.JSONDecodeError as exc:
                raise ValueError(f"Failed to parse mapping JSON: {exc}")
    return mapping


def read_weights_csv(path: str, mapping: Dict[str, str]) -> Dict[date, float]:
    """Parse a weight log CSV and return a mapping of dates to weight (kg).

    :param path: Path to the weights CSV file.
    :param mapping: Column name mapping.
    :return: A dict mapping date objects to kilogram values.
    """
    results: Dict[date, float] = OrderedDict()
    for row in safe_csv_reader(path):
        date_col = mapping.get("date", "date")
        weight_col = mapping.get("weight", "weight")
        unit_col = mapping.get("unit", "unit")
        date_str = row.get(date_col) or row.get(date_col.capitalize())
        if not date_str:
            continue
        try:
            d = parse_date(date_str)
        except Exception:
            continue
        weight_val = row.get(weight_col) or row.get(weight_col.capitalize())
        # Determine unit: prefer explicit unit column; otherwise infer from the weight column name
        unit_val = row.get(unit_col) or row.get(unit_col.capitalize())
        inferred_unit = None
        if unit_val:
            inferred_unit = unit_val
        else:
            # Infer from column header (e.g. 'Weight (lbs)')
            header_lower = weight_col.lower()
            if 'lb' in header_lower:
                inferred_unit = 'lb'
            elif 'kg' in header_lower:
                inferred_unit = 'kg'
        try:
            weight_kg = normalize_weight(weight_val, inferred_unit)
        except Exception:
            continue
        # Overwrite duplicates with the latest value
        results[d] = weight_kg
    return results


def read_nutrition_csv(path: str, mapping: Dict[str, str]) -> Dict[date, Dict[str, float]]:
    """Parse a nutrition CSV and return a mapping of dates to nutrient values.

    :param path: Path to the nutrition CSV file.
    :param mapping: Column name mapping.
    :return: A dict mapping date objects to dictionaries with keys
      'calories', 'protein_g', 'carbs_g', 'fat_g'.
    """
    results: Dict[date, Dict[str, float]] = OrderedDict()
    for row in safe_csv_reader(path):
        date_col = mapping.get("date", "date")
        date_str = row.get(date_col) or row.get(date_col.capitalize())
        if not date_str:
            continue
        try:
            d = parse_date(date_str)
        except Exception:
            continue
        def get_float(col_name: str) -> float:
            val = row.get(mapping.get(col_name, col_name)) or row.get(mapping.get(col_name, col_name).capitalize())
            if val is None or val == "":
                return 0.0
            try:
                return float(val)
            except ValueError:
                return 0.0
        results[d] = {
            "calories": get_float("calories"),
            "protein_g": get_float("protein_g"),
            "carbs_g": get_float("carbs_g"),
            "fat_g": get_float("fat_g"),
        }
    return results


def process_data(
    weights_csv: Optional[str], nutrition_csv: Optional[str], mapping: Dict[str, str]
) -> Tuple[Dict[date, float], Dict[date, Dict[str, float]]]:
    """Read both CSV files and return parsed results.

    :param weights_csv: Path to weights CSV or None.
    :param nutrition_csv: Path to nutrition CSV or None.
    :param mapping: Column mapping.
    :return: Tuple of (weights dict, nutrition dict).
    """
    weight_data: Dict[date, float] = {}
    nutrition_data: Dict[date, Dict[str, float]] = {}
    if weights_csv:
        weight_data = read_weights_csv(weights_csv, mapping)
    if nutrition_csv:
        nutrition_data = read_nutrition_csv(nutrition_csv, mapping)
    return weight_data, nutrition_data


def upsert_data(
    weight_data: Dict[date, float],
    nutrition_data: Dict[date, Dict[str, float]],
    user_id: int,
) -> Tuple[int, int]:
    """Insert or update rows into the database.

    Returns a tuple (bodyweight_count, nutrition_count) representing
    how many rows were upserted or updated in each table.  If
    SQLAlchemy or the database is unavailable, raises an exception.

    :param weight_data: Mapping of date to bodyweight (kg).
    :param nutrition_data: Mapping of date to nutrient dicts.
    :param user_id: The target user ID.
    :return: Counts of rows processed for bodyweight and nutrition.
    """
    try:
        from ..models.bodyweight_entry import BodyweightEntry  # type: ignore
        from ..models.nutrition_entry import NutritionEntry  # type: ignore
        from ..core.database import SessionLocal  # type: ignore
    except Exception as exc:
        raise RuntimeError(
            "Database models or SQLAlchemy unavailable; cannot upsert data"
        ) from exc
    session = SessionLocal()
    bw_count = 0
    nut_count = 0
    try:
        # Upsert bodyweight entries
        for d, w in weight_data.items():
            entry = (
                session.query(BodyweightEntry)
                .filter_by(user_id=user_id, date=d)
                .one_or_none()
            )
            if entry:
                if entry.bodyweight_kg != w:
                    entry.bodyweight_kg = w
                    bw_count += 1
            else:
                new_entry = BodyweightEntry(user_id=user_id, date=d, bodyweight_kg=w)
                session.add(new_entry)
                bw_count += 1
        # Upsert nutrition entries
        for d, vals in nutrition_data.items():
            entry = (
                session.query(NutritionEntry)
                .filter_by(user_id=user_id, date=d)
                .one_or_none()
            )
            if entry:
                changed = False
                for key in ["calories", "protein_g", "carbs_g", "fat_g"]:
                    new_val = vals.get(key)
                    if getattr(entry, key) != new_val:
                        setattr(entry, key, new_val)
                        changed = True
                if changed:
                    nut_count += 1
            else:
                new_entry = NutritionEntry(
                    user_id=user_id,
                    date=d,
                    calories=vals.get("calories", 0),
                    protein_g=vals.get("protein_g", 0),
                    carbs_g=vals.get("carbs_g", 0),
                    fat_g=vals.get("fat_g", 0),
                )
                session.add(new_entry)
                nut_count += 1
        session.commit()
        return bw_count, nut_count
    finally:
        session.close()


def main(argv: Optional[Iterable[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Import MacroFactor CSV exports.")
    parser.add_argument(
        "--weights-csv",
        dest="weights_csv",
        help="Path to CSV file containing daily weights (scale weight)",
    )
    parser.add_argument(
        "--nutrition-csv",
        dest="nutrition_csv",
        help="Path to CSV file containing daily nutrition macros",
    )
    parser.add_argument(
        "--user-id",
        type=int,
        required=True,
        help="User ID for which to import data",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="If set, print summary and do not write to the database",
    )
    parser.add_argument(
        "--map-json",
        dest="map_json",
        help="Optional JSON file specifying custom column names",
    )
    args = parser.parse_args(argv)
    # Load mapping
    try:
        mapping = load_mapping(args.map_json)
    except Exception as exc:
        print(f"Error loading mapping file: {exc}", file=sys.stderr)
        sys.exit(1)
    # Process CSVs
    weight_data, nutrition_data = process_data(args.weights_csv, args.nutrition_csv, mapping)
    # Dry-run behaviour
    if args.dry_run:
        # Print counts and samples
        print(f"Weights: {len(weight_data)} row(s) to upsert")
        print(f"Nutrition: {len(nutrition_data)} row(s) to upsert")
        # Show up to 3 examples from each
        from itertools import islice
        print("Sample bodyweight entries:")
        for d, w in islice(weight_data.items(), 3):
            print(f"  {d}: {w:.2f} kg")
        print("Sample nutrition entries:")
        for d, vals in islice(nutrition_data.items(), 3):
            print(f"  {d}: calories={vals['calories']}, protein={vals['protein_g']}, carbs={vals['carbs_g']}, fat={vals['fat_g']}")
        return
    # Non dry-run: attempt database upsert
    try:
        bw_count, nut_count = upsert_data(weight_data, nutrition_data, args.user_id)
        print(f"Inserted/updated {bw_count} bodyweight entries and {nut_count} nutrition entries")
    except Exception as exc:
        print(f"Failed to upsert into database: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()