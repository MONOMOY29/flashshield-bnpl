"""Deterministic, dependency-free entity-relationship graph analysis (M4).

Builds an event-local bipartite/multi-entity graph from identifiers present in
a single mandate event (mandate, merchant, VPA, shared payees, linked URLs,
and related mandates) using only Python standard-library structures.

Note: Performs event-local relationship analysis only. Does not query external
databases, invent case IDs, or claim that a relationship proves fraud.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from data_ml.features import LEAKAGE_KEYS

MAX_GRAPH_RISK_CONTRIBUTION = 0.70


@dataclass(frozen=True)
class GraphNode:
    node_id: str
    node_type: str
    normalized_value: str
    raw_value: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GraphEdge:
    source: str
    relationship: str
    target: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GraphSignal:
    code: str
    evidence_type: str
    entity_type: str
    observed_count: int
    severity: str
    contribution: float
    explanation: str

    def format_text(self) -> str:
        return (
            f"{self.code} | evidence_type={self.evidence_type} | entity_type={self.entity_type} | "
            f"count={self.observed_count} | severity={self.severity} | "
            f"contribution=+{self.contribution:.2f} | {self.explanation}"
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().upper()
    return cleaned if cleaned else None


def _normalize_vpa(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip().lower()
    return cleaned if cleaned else None


def _normalize_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    parts = urlsplit(raw)
    if not parts.scheme and not parts.netloc:
        return raw.lower().rstrip("/")
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or ""
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def _unique_normalized(
    items: Any,
    normalizer: Any,
) -> tuple[list[str], int]:
    """Return sorted unique normalized values and count of duplicate inputs collapsed."""
    if not isinstance(items, list):
        return [], 0
    seen: dict[str, str] = {}
    raw_valid = 0
    for item in items:
        norm = normalizer(item)
        if norm is not None:
            raw_valid += 1
            seen.setdefault(norm, norm)
    unique_sorted = sorted(seen.keys())
    duplicates_collapsed = max(0, raw_valid - len(unique_sorted))
    return unique_sorted, duplicates_collapsed


def _connected_components(
    node_ids: list[str],
    edges: list[GraphEdge],
) -> list[list[str]]:
    adj: dict[str, set[str]] = {nid: set() for nid in node_ids}
    for edge in edges:
        if edge.source in adj and edge.target in adj:
            adj[edge.source].add(edge.target)
            adj[edge.target].add(edge.source)

    visited: set[str] = set()
    components: list[list[str]] = []
    for nid in sorted(node_ids):
        if nid in visited:
            continue
        comp: list[str] = []
        queue: deque[str] = deque([nid])
        visited.add(nid)
        while queue:
            cur = queue.popleft()
            comp.append(cur)
            for nxt in sorted(adj[cur]):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        components.append(sorted(comp))
    return components


def analyze_entity_relationships(event: dict[str, Any]) -> dict[str, Any]:
    """Build an event-local entity relationship graph and extract signals/candidates."""
    if not isinstance(event, dict):
        raise TypeError("event must be a dictionary")
    if isinstance(event.get("event"), dict) and any(k in event for k in LEAKAGE_KEYS):
        raise ValueError(
            "analyze_entity_relationships expects the inner event dict, not the dataset wrapper"
        )

    mandate_raw = str(event.get("mandate_id") or "").strip()
    merchant_raw = str(event.get("merchant_id") or "").strip()
    mandate_norm = _normalize_id(mandate_raw) or "UNKNOWN_MANDATE"
    merchant_norm = _normalize_id(merchant_raw) or "UNKNOWN_MERCHANT"
    vpa_norm = _normalize_vpa(event.get("merchant_vpa"))

    nodes: dict[str, GraphNode] = {}
    edges_set: set[tuple[str, str, str]] = set()

    mandate_nid = f"mandate:{mandate_norm}"
    merchant_nid = f"merchant:{merchant_norm}"
    nodes[mandate_nid] = GraphNode(mandate_nid, "mandate", mandate_norm, mandate_raw or mandate_norm)
    nodes[merchant_nid] = GraphNode(
        merchant_nid, "merchant", merchant_norm, merchant_raw or merchant_norm
    )
    edges_set.add((mandate_nid, "billed_by", merchant_nid))

    vpa_nid: str | None = None
    if vpa_norm is not None:
        vpa_nid = f"vpa:{vpa_norm}"
        nodes[vpa_nid] = GraphNode(vpa_nid, "vpa", vpa_norm, str(event.get("merchant_vpa")).strip())
        edges_set.add((merchant_nid, "uses_vpa", vpa_nid))

    shared_payees, payee_dups = _unique_normalized(event.get("shared_payees"), _normalize_vpa)
    linked_urls, url_dups = _unique_normalized(event.get("linked_urls"), _normalize_url)
    raw_related_mandates, mandate_dups = _unique_normalized(
        event.get("related_mandates"), _normalize_id
    )

    self_mandate_ref = mandate_norm in raw_related_mandates
    related_mandates = [m for m in raw_related_mandates if m != mandate_norm]

    for payee in shared_payees:
        nid = f"payee:{payee}"
        nodes[nid] = GraphNode(nid, "shared_payee", payee, payee)
        edges_set.add((mandate_nid, "shares_payee", nid))

    for url in linked_urls:
        nid = f"url:{url}"
        nodes[nid] = GraphNode(nid, "linked_url", url, url)
        edges_set.add((mandate_nid, "linked_to_url", nid))

    for rel_mnd in related_mandates:
        nid = f"mandate:{rel_mnd}"
        nodes[nid] = GraphNode(nid, "mandate", rel_mnd, rel_mnd)
        edges_set.add((mandate_nid, "related_to_mandate", nid))

    edges = [
        GraphEdge(source=s, relationship=r, target=t)
        for s, r, t in sorted(edges_set)
    ]
    node_list = [nodes[nid] for nid in sorted(nodes.keys())]

    # Degrees
    degrees: dict[str, int] = {nid: 0 for nid in nodes}
    for e in edges:
        degrees[e.source] += 1
        degrees[e.target] += 1

    components = _connected_components(list(nodes.keys()), edges)
    mandate_component = next((c for c in components if mandate_nid in c), [mandate_nid])

    # Identifier reuse checks: merchant VPA matches a shared payee, duplicates collapsed, or dense pattern
    vpa_reused_as_shared_payee = vpa_norm is not None and vpa_norm in shared_payees
    total_dups = payee_dups + url_dups + mandate_dups + int(self_mandate_ref)
    total_relationship_targets = len(shared_payees) + len(linked_urls) + len(related_mandates)

    active_rel_types = (
        int(len(shared_payees) > 0)
        + int(len(linked_urls) > 0)
        + int(len(related_mandates) > 0)
    )

    signals: list[GraphSignal] = []

    if shared_payees:
        contrib = 0.42 if len(shared_payees) == 1 else 0.48
        signals.append(
            GraphSignal(
                code="GRAPH_SHARED_PAYEE",
                evidence_type="relationship",
                entity_type="shared_payee",
                observed_count=len(shared_payees),
                severity="high",
                contribution=contrib,
                explanation=(
                    "Mandate connects to downstream payee identifier(s) shared across "
                    "multiple synthetic/reported contexts; requires review."
                ),
            )
        )

    if linked_urls:
        contrib = 0.22 if len(linked_urls) == 1 else 0.28
        signals.append(
            GraphSignal(
                code="GRAPH_LINKED_URL",
                evidence_type="relationship",
                entity_type="linked_url",
                observed_count=len(linked_urls),
                severity="medium",
                contribution=contrib,
                explanation="Mandate links to suspicious external renewal/mandate URL(s).",
            )
        )

    if related_mandates:
        contrib = 0.12 if len(related_mandates) == 1 else 0.18
        signals.append(
            GraphSignal(
                code="GRAPH_RELATED_MANDATE",
                evidence_type="relationship",
                entity_type="related_mandate",
                observed_count=len(related_mandates),
                severity="low" if len(related_mandates) == 1 else "medium",
                contribution=contrib,
                explanation="Event references related mandate identifier(s) within the same component.",
            )
        )

    if active_rel_types >= 2:
        signals.append(
            GraphSignal(
                code="GRAPH_MULTI_ENTITY_CONNECTION",
                evidence_type="structural",
                entity_type="multi_entity",
                observed_count=active_rel_types,
                severity="high",
                contribution=0.10,
                explanation=(
                    "Multiple independent relationship types connect this mandate "
                    "within a single connected component."
                ),
            )
        )

    if vpa_reused_as_shared_payee or total_dups > 0 or total_relationship_targets >= 4:
        reuse_count = max(1, int(vpa_reused_as_shared_payee) + total_dups + (1 if total_relationship_targets >= 4 else 0))
        signals.append(
            GraphSignal(
                code="GRAPH_IDENTIFIER_REUSE",
                evidence_type="pattern",
                entity_type="identifier_reuse",
                observed_count=reuse_count,
                severity="medium",
                contribution=0.08,
                explanation=(
                    "Repeated, overlapping, or dense identifier pattern observed across "
                    "mandate/merchant/relationship fields."
                ),
            )
        )

    raw_graph_risk = sum(s.contribution for s in signals)
    if not math.isfinite(raw_graph_risk):
        raw_graph_risk = 0.0
    graph_risk = round(min(MAX_GRAPH_RISK_CONTRIBUTION, max(0.0, raw_graph_risk)), 3)

    # Strong graph evidence cannot be neutralized by generic benign indicators
    strong_graph_evidence = bool(
        shared_payees
        or active_rel_types >= 2
        or len(linked_urls) >= 2
        or len(related_mandates) >= 2
        or vpa_reused_as_shared_payee
    )

    # Build deduplicated, unfabricated linked_case_candidates preserving source identifiers
    candidates: list[str] = []
    for rel_mnd in related_mandates:
        candidates.append(
            f"related_entity:mandate={rel_mnd} | source_mandate={mandate_norm} | "
            "reason=linked_related_mandate (unconfirmed_candidate)"
        )
    for payee in shared_payees:
        candidates.append(
            f"related_entity:shared_payee={payee} | source_mandate={mandate_norm} | "
            f"source_merchant={merchant_norm} | reason=shared_downstream_payee (unconfirmed_candidate)"
        )
    for url in linked_urls:
        candidates.append(
            f"related_entity:linked_url={url} | source_mandate={mandate_norm} | "
            f"source_merchant={merchant_norm} | reason=linked_suspicious_url (unconfirmed_candidate)"
        )

    # Deterministic deduplication while keeping stable sorted order
    deduped_candidates = sorted(set(candidates))

    return {
        "nodes": [n.to_dict() for n in node_list],
        "edges": [e.to_dict() for e in edges],
        "summary": {
            "node_count": len(node_list),
            "edge_count": len(edges),
            "component_count": len(components),
            "mandate_component_size": len(mandate_component),
            "mandate_degree": degrees[mandate_nid],
            "shared_payee_count": len(shared_payees),
            "linked_url_count": len(linked_urls),
            "related_mandate_count": len(related_mandates),
            "active_relationship_types": active_rel_types,
            "total_relationship_targets": total_relationship_targets,
            "duplicates_collapsed": total_dups,
            "vpa_reused_as_shared_payee": vpa_reused_as_shared_payee,
            "strong_graph_evidence": strong_graph_evidence,
        },
        "entity_graph_signals": [s.format_text() for s in signals],
        "graph_signal_details": [s.to_dict() for s in signals],
        "linked_case_candidates": deduped_candidates,
        "graph_risk_contribution": graph_risk,
        "strong_graph_evidence": strong_graph_evidence,
    }
