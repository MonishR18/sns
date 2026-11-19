"""Test SNA syllabus extensions implementation and symbol mapping."""

import importlib
import networkx as nx
from engines.extensions import (
    compute_louvain_communities,
    compute_hits,
    compute_girvan_newman,
    compute_link_prediction,
    compute_power_law_fit,
    compute_robustness_analysis,
    run_all_extensions,
)
from routers.syllabus import SYLLABUS_DATA


def test_every_syllabus_concept_maps_to_real_symbol():
    """Every concept in syllabus must reference a real Python module and function."""
    for concept in SYLLABUS_DATA:
        impl = concept.get("implemented_in")
        assert impl, f"Concept {concept['id']} missing implemented_in"
        filepath, func_name = impl.split("::")

        # Convert backend/engines/foo.py to engines.foo
        mod_path = filepath.replace("backend/", "").replace(".py", "").replace("/", ".")
        mod = importlib.import_module(mod_path)
        assert mod is not None, f"Could not import module {mod_path}"

        # If method on class: ClassName.method_name
        if "." in func_name:
            cls_name, m_name = func_name.split(".")
            cls = getattr(mod, cls_name)
            assert hasattr(cls, m_name), f"Class {cls_name} missing method {m_name}"
        else:
            assert hasattr(mod, func_name), f"Module {mod_path} missing function {func_name}"


def test_louvain_and_greedy_modularity():
    G = nx.erdos_renyi_graph(60, 0.12, directed=True, seed=42)
    res = compute_louvain_communities(G, seed=42)
    assert "louvain_modularity" in res
    assert "greedy_modularity" in res
    assert res["louvain_count"] > 0


def test_hits_algorithm():
    G = nx.fast_gnp_random_graph(50, 0.15, directed=True, seed=42)
    res = compute_hits(G, top_k=5)
    assert len(res["top_authorities"]) <= 5
    assert len(res["top_hubs"]) <= 5
    assert -1.0 <= res["pagerank_authority_correlation"] <= 1.0


def test_girvan_newman_induced():
    G = nx.barabasi_albert_graph(40, 2, seed=42).to_directed()
    res = compute_girvan_newman(G, max_nodes=30, seed=42)
    assert res["subgraph_nodes"] > 0
    assert 0.0 <= res["nmi_with_louvain"] <= 1.0


def test_link_prediction_and_auc():
    G = nx.erdos_renyi_graph(60, 0.15, directed=True, seed=42)
    res = compute_link_prediction(G, top_influencer_ids=[0, 1], seed=42)
    assert 0.0 <= res["held_out_auc"] <= 1.0


def test_power_law_fit():
    G = nx.barabasi_albert_graph(100, 3, seed=42).to_directed()
    res = compute_power_law_fit(G, k_min=2)
    assert res["alpha"] > 1.0
    assert "comparison" in res


def test_robustness_analysis():
    G = nx.barabasi_albert_graph(80, 2, seed=42).to_directed()
    res = compute_robustness_analysis(G, appeal_factor=0.5, seed=42)
    assert len(res["results"]) == 9  # 3 fractions * 3 strategies
    for row in res["results"]:
        assert 0.0 <= row["remaining_giant_ratio"] <= 1.0
