#!/usr/bin/env python3
"""
run_grid.py — ViralScope Grid Experiment Script

Runs every content scenario (28) × every simulation profile (5) × {IC, LT}
at 500 nodes with 5 runs (= 280 runs). Pre-caches network per profile for speed.
Writes backend/data/grid_results.csv and prints acceptance summary.
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_BACKEND = os.path.dirname(_HERE)
sys.path.insert(0, _BACKEND)

from engines.demographic_engine import DemographicEngine
from engines.diffusion_engine import DiffusionEngine
from engines.network_analysis import NetworkAnalyzer
from engines.network_generator import NetworkGenerator
from engines.virality_scorer import ViralityScorer

_DATA_DIR = os.path.join(_BACKEND, "data")
_CATALOG_PATH = os.path.join(_DATA_DIR, "content_catalog.json")
_PROFILES_PATH = os.path.join(_DATA_DIR, "simulation_profiles.json")
_OUTPUT_CSV = os.path.join(_DATA_DIR, "grid_results.csv")

N_NODES = 500
N_RUNS = 5
N_SEEDS = 5
SEED = 42
DEMOGRAPHIC_MODE = "india_weighted"


def load_catalog() -> list[dict]:
    with open(_CATALOG_PATH, encoding="utf-8") as f:
        catalog = json.load(f)
    scenarios = []
    for category in catalog.get("categories", []):
        for scenario in category.get("scenarios", []):
            enriched = dict(scenario)
            enriched["category"] = category.get("label", "")
            enriched["category_id"] = category.get("id", "")
            scenarios.append(enriched)
    return scenarios


def load_profiles() -> list[dict]:
    with open(_PROFILES_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("profiles", [])


def main() -> None:
    scenarios = load_catalog()
    profiles = load_profiles()
    models = ["IC", "LT"]

    print(f"Pre-generating networks for {len(profiles)} profiles at N={N_NODES}...")
    demo_engine = DemographicEngine()
    demo_data = demo_engine.generate_distribution(
        mode=DEMOGRAPHIC_MODE, n_nodes=N_NODES, seed=SEED
    )

    networks = {}
    generator = NetworkGenerator()
    analyzer = NetworkAnalyzer()

    for p in profiles:
        G = generator.generate(profile=p, n_nodes=N_NODES, seed=SEED, demographic_data=demo_data)
        node_data = {int(nid): dict(attrs) for nid, attrs in G.nodes(data=True)}
        metrics = analyzer.compute_metrics(G, seed=SEED)
        pr = metrics.pop("pagerank", {})
        comms = metrics.get("communities", [])
        networks[p["id"]] = {
            "G": G,
            "node_data": node_data,
            "metrics": metrics,
            "pagerank": pr,
            "communities": comms,
        }

    diffusion = DiffusionEngine()
    scorer = ViralityScorer()

    india_weights = demo_engine.INDIA_WEIGHTS
    total_w = sum(india_weights.values())

    total = len(scenarios) * len(profiles) * len(models)
    print(f"Running grid: {len(scenarios)} scenarios × {len(profiles)} profiles × 2 models = {total} cases")

    fieldnames = [
        "content_id", "content_topic", "category",
        "appeal_factor", "pop_weighted_affinity", "appeal_x_affinity",
        "profile_id", "model",
        "mean_activated", "std_activated", "mean_reach_pct",
        "vi_score", "vi_std", "classification",
        "reach_component", "velocity_component", "community_cov", "cascade_depth",
        "calibrated_base_prob",
    ]

    rows = []
    t0 = time.time()

    with open(_OUTPUT_CSV, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        idx = 0
        for content in scenarios:
            aff = content.get("age_affinity", {})
            pop_weighted_affinity = sum(
                aff.get(ag, 0.5) * w / total_w for ag, w in india_weights.items()
            )
            appeal = float(content.get("appeal_factor", 0.5))
            appeal_x_aff = round(appeal * pop_weighted_affinity, 4)

            for profile in profiles:
                net = networks[profile["id"]]
                G = net["G"]
                node_data = net["node_data"]
                metrics = net["metrics"]
                pagerank = net["pagerank"]
                comms = net["communities"]

                for model in models:
                    idx += 1
                    multi_result = diffusion.run_multiple_simulations(
                        G=G,
                        content=content,
                        profile=profile,
                        node_data=node_data,
                        n_runs=N_RUNS,
                        model=model,
                        seed=SEED,
                        n_seeds=N_SEEDS,
                        seed_strategy="affinity",
                        communities=comms,
                        pagerank=pagerank,
                    )

                    virality = scorer.compute_virality_across_runs(
                        all_runs=multi_result["all_runs"],
                        network_metrics=metrics,
                        content=content,
                        node_data=node_data,
                    )

                    row = {
                        "content_id": content["id"],
                        "content_topic": content.get("topic", ""),
                        "category": content.get("category", ""),
                        "appeal_factor": appeal,
                        "pop_weighted_affinity": round(pop_weighted_affinity, 4),
                        "appeal_x_affinity": appeal_x_aff,
                        "profile_id": profile["id"],
                        "model": model,
                        "mean_activated": multi_result["mean_activated"],
                        "std_activated": multi_result["std_activated"],
                        "mean_reach_pct": round(multi_result["mean_activated"] / N_NODES * 100, 2),
                        "vi_score": virality["score"],
                        "vi_std": virality.get("score_std", 0.0),
                        "classification": virality["classification"],
                        "reach_component": virality["components"]["reach"],
                        "velocity_component": virality["components"]["velocity"],
                        "community_cov": virality["components"]["community_coverage"],
                        "cascade_depth": virality["components"]["cascade_depth"],
                        "calibrated_base_prob": multi_result.get("calibrated_base_prob", 0.08),
                    }
                    rows.append(row)
                    writer.writerow(row)

                    if idx % 20 == 0 or idx == total:
                        print(
                            f"[{idx:3d}/{total}] {content['id']:8s} × {profile['id']:22s} × {model:2s}"
                            f" | VI={row['vi_score']:5.1f} [{row['classification']:9s}]"
                            f" reach={row['mean_reach_pct']:5.1f}%"
                        )
        csvfile.flush()
    elapsed = time.time() - t0
    print(f"\nGrid completed in {elapsed:.1f}s ({elapsed/total*1000:.1f}ms/run).")

    # --- Summary & Acceptance Checks ---
    from collections import Counter
    ic_rows = [r for r in rows if r["model"] == "IC"]
    all_classes = Counter(r["classification"] for r in ic_rows)

    print("\n" + "=" * 50)
    print("PHASE 1 ACCEPTANCE CHECKS")
    print("=" * 50)
    print(f"\nIC Classification Distribution ({len(ic_rows)} runs):")
    for cls in ["Very High", "High", "Medium", "Low"]:
        count = all_classes.get(cls, 0)
        pct = count / len(ic_rows) * 100 if ic_rows else 0
        flag = " ⚠️ EXCEEDS 45%" if pct > 45 else ""
        print(f"  {cls:12s}: {count:3d} ({pct:5.1f}%){flag}")

    # Check (a): all four classes present
    check_a = len(all_classes) == 4
    status_a = "PASS ✅" if check_a else "FAIL ❌"
    print(f"\n(a) All 4 classes present in IC grid: {status_a} ({set(all_classes)})")

    # Check (b): no class > 45%
    max_pct = max(all_classes.get(c, 0) / len(ic_rows) * 100 for c in all_classes) if ic_rows else 0
    check_b = max_pct <= 45.0
    status_b = "PASS ✅" if check_b else "FAIL ❌"
    print(f"(b) No single class exceeds 45%: {status_b} (max: {max_pct:.1f}%)")

    # Check (c): Spearman correlation
    check_c = False
    try:
        from scipy.stats import spearmanr
        x = [r["appeal_x_affinity"] for r in ic_rows]
        y = [r["vi_score"] for r in ic_rows]
        corr, pval = spearmanr(x, y)
        check_c = corr >= 0.5
        status_c = "PASS ✅" if check_c else "FAIL ❌"
        print(f"(c) Spearman correlation(appeal×affinity, VI) >= 0.5: {status_c} (corr={corr:.3f}, p={pval:.2e})")
    except Exception as e:
        print(f"(c) Spearman test error: {e}")

    # Check (d): std > 0 for ≥ 80% of cases
    std_nonzero = sum(1 for r in rows if r["std_activated"] > 0)
    pct_nonzero = std_nonzero / len(rows) * 100 if rows else 0
    check_d = pct_nonzero >= 80.0
    status_d = "PASS ✅" if check_d else "FAIL ❌"
    print(f"(d) Mean reach std > 0 for >= 80% cases: {status_d} ({std_nonzero}/{len(rows)} = {pct_nonzero:.1f}%)")

    print(f"\nOutput written to: {_OUTPUT_CSV}")
    return check_a and check_b and check_c and check_d


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
