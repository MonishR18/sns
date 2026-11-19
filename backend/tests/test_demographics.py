"""Test demographic distributions, cohorts, India weights, and cross-age matrix."""

import json
import os
from engines.demographic_engine import DemographicEngine


def test_balanced_cohorts_equal():
    """In balanced mode, cohort sizes must be equal within +-1."""
    engine = DemographicEngine()
    for n in [300, 500, 1000]:
        dist = engine.generate_distribution("balanced", n_nodes=n, seed=42)
        counts = list(dist["distribution"].values())
        assert sum(counts) == n
        assert max(counts) - min(counts) <= 1, f"Balanced mode unequal: {dist['distribution']}"


def test_india_age_weights_sum_to_one():
    """India age weights from india_age_weights.json must sum to 1.0."""
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    weights_path = os.path.join(data_dir, "india_age_weights.json")
    with open(weights_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    weights = data["cohort_shares"]
    total = sum(weights.values())
    assert abs(total - 1.0) < 1e-4, f"India age weights sum to {total}, expected 1.0"
    assert data.get("source") is not None


def test_content_catalog_affinities_and_assumptions():
    """All 28 scenarios in content_catalog.json must have 6 valid affinities in [0, 1] and assumption=True."""
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    catalog_path = os.path.join(data_dir, "content_catalog.json")
    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    expected_cohorts = {"18-24", "25-34", "35-44", "45-54", "55-64", "65+"}
    total_scenarios = 0

    for cat in catalog.get("categories", []):
        for sc in cat.get("scenarios", []):
            total_scenarios += 1
            affinities = sc.get("age_affinity", {})
            cohort_keys = {k for k in affinities.keys() if k != "assumption"}
            assert cohort_keys == expected_cohorts
            for cohort in cohort_keys:
                val = affinities[cohort]
                assert 0.0 <= val <= 1.0, f"Affinity out of bounds: {sc['id']} {cohort}={val}"
            assert affinities.get("assumption") is True or sc.get("assumption") is True

    assert total_scenarios == 28, f"Expected 28 scenarios, found {total_scenarios}"


def test_cross_age_transmission_matrix_sums():
    """Active rows in the cross-age transmission matrix must sum to 1.0."""
    engine = DemographicEngine()
    node_data = {
        0: {"age_group": "18-24"},
        1: {"age_group": "25-34"},
        2: {"age_group": "18-24"},
        3: {"age_group": "35-44"},
    }
    activated_by = {
        1: 0,  # 18-24 -> 25-34
        2: 0,  # 18-24 -> 18-24
        3: 1,  # 25-34 -> 35-44
    }

    matrix = engine.compute_transmission_matrix(activated_by, node_data)
    assert len(matrix) == 6

    # Row 18-24 has 2 activations (to 18-24 and 25-34), each 0.5
    row_18 = matrix["18-24"]
    row_sum = sum(row_18.values())
    assert abs(row_sum - 1.0) < 1e-6
