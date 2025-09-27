"""Tests for the MacroFactor CSV import script.

These tests focus on parsing and normalising data from CSV inputs.  They
do not exercise database interactions, as SQLAlchemy may not be
available in the testing environment.
"""

import io
import tempfile
from typing import Dict

import pytest

from app.etl import util
from app.etl import import_macrofactor as importer


def test_parse_date_variants():
    """Ensure date parsing accepts several common formats."""
    assert util.parse_date("2025-05-10").isoformat() == "2025-05-10"
    assert util.parse_date("05/10/2025").isoformat() == "2025-05-10"
    assert util.parse_date("5/10/25").isoformat() == "2025-05-10"


def test_normalize_weight_lbs_to_kg():
    """Weights in pounds are converted to kilograms with reasonable precision."""
    kg = util.normalize_weight("200", "lb")
    # 200 lb ≈ 90.7185 kg
    assert abs(kg - 90.7185) < 0.01


def test_read_weights_and_nutrition_csv(tmp_path):
    """Parsing of CSV files returns the correct dict structures."""
    weights_csv = tmp_path / "weights.csv"
    nutrition_csv = tmp_path / "nutrition.csv"
    # Create a weights CSV with duplicate date entries and units
    weights_csv.write_text(
        "Date,Weight (lbs),Fat Percent\n"
        "2025-05-10,200.0,\n"
        "2025-05-10,205.0,\n"  # Duplicate date with later value
        "05/12/2025,180,\n"
    )
    # Create a nutrition CSV
    nutrition_csv.write_text(
        "Date,Calories (kcal),Protein (g),Carbs (g),Fat (g)\n"
        "2025-05-10,2700,200,300,80\n"
        "05/12/25,2600,180,250,70\n"
    )
    mapping = {
        "date": "Date",
        "weight": "Weight (lbs)",
        "calories": "Calories (kcal)",
        "protein_g": "Protein (g)",
        "carbs_g": "Carbs (g)",
        "fat_g": "Fat (g)",
    }
    weight_data = importer.read_weights_csv(str(weights_csv), mapping)
    nutrition_data = importer.read_nutrition_csv(str(nutrition_csv), mapping)
    # Should have two unique dates for weights; duplicate overwritten
    assert len(weight_data) == 2
    # 2025-05-10 should map to the second value (205 lb ≈ 92.9864 kg)
    first_date = util.parse_date("2025-05-10")
    assert abs(weight_data[first_date] - 92.9864) < 0.01
    # Nutrition data should parse both rows
    assert len(nutrition_data) == 2
    # Check macros parsed correctly
    d1 = util.parse_date("2025-05-10")
    assert nutrition_data[d1]["calories"] == 2700
    assert nutrition_data[d1]["protein_g"] == 200
    assert nutrition_data[d1]["carbs_g"] == 300
    assert nutrition_data[d1]["fat_g"] == 80


def test_process_data_and_idempotency(tmp_path):
    """process_data returns consistent results across calls (idempotent)."""
    w_csv = tmp_path / "w.csv"
    n_csv = tmp_path / "n.csv"
    w_csv.write_text("date,weight\n2025-01-01,100\n2025-01-02,110\n")
    n_csv.write_text("date,calories,protein_g,carbs_g,fat_g\n2025-01-01,2000,150,250,60\n")
    mapping = importer.DEFAULT_MAPPING
    weights1, nutrition1 = importer.process_data(str(w_csv), str(n_csv), mapping)
    weights2, nutrition2 = importer.process_data(str(w_csv), str(n_csv), mapping)
    assert weights1 == weights2
    assert nutrition1 == nutrition2