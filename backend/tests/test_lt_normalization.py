"""Test Linear Threshold incoming weight normalization and threshold mechanics.

API facts (verified):
  DiffusionEngine.run_linear_threshold(G, seed_nodes, thresholds, influence_weights, max_rounds, seed)
  DiffusionEngine.compute_propagation_probs(G, content, node_data, base_prob, seed) -> dict[(u,v), float]
  DiffusionEngine.compute_lt_weights(G, propagation_probs) -> dict[(u,v), float]  (normalized per-node)
  DiffusionEngine.run_multiple_simulations(G, content, profile, node_data, ...) -> dict (high-level)
  DemographicEngine.generate_distribution(...) returns {"distribution": {age_group: ...}, ...}
"""

import random
from engines.network_generator import NetworkGenerator
from engines.diffusion_engine import DiffusionEngine
from engines.demographic_engine import DemographicEngine


def test_linear_threshold_weights_sum_to_at_most_one():
    """For every node, the sum of incoming neighbor influence weights must be <= 1.0."""
    generator = NetworkGenerator()
    demo_engine = DemographicEngine()
    diffusion = DiffusionEngine()

    demo_data = demo_engine.generate_distribution("india_weighted", n_nodes=200, seed=42)
    # Key returned is "distribution", not "proportions"
    age_keys = list(demo_data["distribution"].keys())

    profile = {
        "id": "platform_neutral",
        "graph_type": "barabasi_albert",
        "base_propagation_prob": 0.25,
        "target_r0": 1.0,
        "reciprocity": 0.5,
    }

    G = generator.generate(profile, n_nodes=200, seed=42, demographic_data=demo_data)
    content = {
        "id": "lt_content",
        "appeal_factor": 0.6,
        "age_affinity": {k: 0.7 for k in age_keys},
        "interest_tags": ["tech"],
    }
    node_data = {int(n): dict(attrs) for n, attrs in G.nodes(data=True)}

    # Build propagation probs then compute LT influence weights
    propagation_probs = diffusion.compute_propagation_probs(G, content, node_data, 0.25, 42)
    lt_weights = diffusion.compute_lt_weights(G, propagation_probs)

    # Assert per-node incoming weight sums are <= 1.0 (the core invariant)
    for node in G.nodes():
        in_weight_sum = sum(lt_weights.get((u, node), 0.0) for u, _ in G.in_edges(node))
        assert in_weight_sum <= 1.0 + 1e-9, (
            f"Node {node} incoming LT weight sum {in_weight_sum:.6f} > 1.0"
        )

    # Also verify LT simulation runs correctly end-to-end
    thresholds = {n: random.Random(42).uniform(0.2, 0.6) for n in G.nodes()}
    run = diffusion.run_linear_threshold(
        G=G,
        seed_nodes=[0, 1, 2, 3, 4],
        thresholds=thresholds,
        influence_weights=lt_weights,
        seed=42,
    )

    assert "total_activated" in run
    assert run["total_activated"] >= 5  # at least the seeds


def test_seed_count_honored():
    """Exact n_seeds requested must be seeded across runs."""
    generator = NetworkGenerator()
    demo_engine = DemographicEngine()
    diffusion = DiffusionEngine()

    demo_data = demo_engine.generate_distribution("india_weighted", n_nodes=200, seed=42)
    # Key returned is "distribution", not "proportions"
    age_keys = list(demo_data["distribution"].keys())

    profile = {
        "id": "platform_neutral",
        "graph_type": "barabasi_albert",
        "base_propagation_prob": 0.2,
        "target_r0": 1.0,
        "reciprocity": 0.5,
    }
    G = generator.generate(profile, n_nodes=200, seed=42, demographic_data=demo_data)
    content = {
        "id": "seed_test",
        "appeal_factor": 0.5,
        "age_affinity": {k: 0.5 for k in age_keys},
        "interest_tags": ["general"],
    }
    node_data = {int(n): dict(attrs) for n, attrs in G.nodes(data=True)}

    for expected_seeds in [1, 7, 20]:
        res = diffusion.run_multiple_simulations(
            G=G,
            content=content,
            profile=profile,
            node_data=node_data,
            n_runs=2,
            model="IC",
            n_seeds=expected_seeds,
            seed_strategy="affinity",
            seed=42,
        )
        assert len(res["best_run"]["seed_nodes"]) == expected_seeds
