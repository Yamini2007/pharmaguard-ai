"""Transparent disproportionality and predictive scoring primitives."""
from __future__ import annotations
from dataclasses import dataclass
from math import exp, log2, sqrt


@dataclass(frozen=True)
class Metrics:
    prr: float
    ror: float
    information_component: float
    bayesian_confidence: float
    signal_positive: bool


def _safe(value: int) -> float:
    """Haldane-Anscombe correction prevents undefined sparse-cell ratios."""
    return float(value) if value > 0 else 0.5


def calculate_prr(a: int, b: int, c: int, d: int) -> float:
    exposed_rate = _safe(a) / (_safe(a) + _safe(b))
    control_rate = _safe(c) / (_safe(c) + _safe(d))
    return round(exposed_rate / control_rate, 4)


def calculate_ror(a: int, b: int, c: int, d: int) -> float:
    return round((_safe(a) * _safe(d)) / (_safe(b) * _safe(c)), 4)


def information_component(a: int, b: int, c: int, d: int) -> float:
    """BCPNN-inspired log2 observed/expected score with light shrinkage."""
    total = a + b + c + d
    expected = ((_safe(a) + _safe(b)) * (_safe(a) + _safe(c))) / max(total, 1)
    # Pseudocount is a conservative Bayesian shrinkage for sparse FAERS cells.
    return round(log2((_safe(a) + 0.5) / (expected + 0.5)), 4)


def bayesian_confidence(a: int, b: int, c: int, d: int) -> float:
    """Posterior probability that exposed reporting rate exceeds background.

    A normal approximation to independent Beta posteriors gives a calibrated,
    explainable confidence estimate without claiming causality.
    """
    alpha_x, beta_x = a + 1, b + 1
    alpha_y, beta_y = c + 1, d + 1
    mean_x, mean_y = alpha_x / (alpha_x + beta_x), alpha_y / (alpha_y + beta_y)
    var_x = alpha_x * beta_x / ((alpha_x + beta_x) ** 2 * (alpha_x + beta_x + 1))
    var_y = alpha_y * beta_y / ((alpha_y + beta_y) ** 2 * (alpha_y + beta_y + 1))
    z = (mean_x - mean_y) / max(sqrt(var_x + var_y), 1e-9)
    return round(100 / (1 + exp(-z)), 2)


def build_metrics(a: int, b: int, c: int, d: int) -> Metrics:
    prr = calculate_prr(a, b, c, d)
    ror = calculate_ror(a, b, c, d)
    ic = information_component(a, b, c, d)
    confidence = bayesian_confidence(a, b, c, d)
    return Metrics(prr, ror, ic, confidence, prr >= 2 and a >= 3 and ic > 0 and confidence >= 80)


def risk_prediction(metrics: Metrics, report_count: int) -> float:
    """Bounded ensemble-like score from signal strength, confidence and volume."""
    signal = min(metrics.prr / 5, 1) * 40 + min(max(metrics.information_component, 0) / 3, 1) * 25
    evidence = metrics.bayesian_confidence * 0.25 + min(log2(report_count + 1) / 10, 1) * 10
    return round(min(signal + evidence, 100), 1)


def severity_prediction(outcome: str, serious_reports: int, total_reports: int) -> float:
    severe_terms = {"death", "anaphylactic", "cardiac arrest", "torsade", "stevens-johnson", "hepatic failure", "suicide"}
    term_weight = 60 if any(term in outcome.lower() for term in severe_terms) else 25
    seriousness_rate = serious_reports / max(total_reports, 1)
    return round(min(term_weight + seriousness_rate * 40, 100), 1)


def cluster_events(reactions: list[list[str]]) -> dict[str, list[str]]:
    """Lightweight deterministic clusters, suitable when no offline model is loaded."""
    buckets = {"cardiovascular": [], "neurologic": [], "gastrointestinal": [], "other": []}
    vocab = {"cardiovascular": ("cardiac", "heart", "qt", "arrhythm", "blood pressure"), "neurologic": ("dizziness", "seizure", "headache", "confusion"), "gastrointestinal": ("nausea", "vomiting", "diarr", "abdominal")}
    for reaction_set in reactions:
        for event in reaction_set:
            key = next((name for name, terms in vocab.items() if any(term in event.lower() for term in terms)), "other")
            if event not in buckets[key]: buckets[key].append(event)
    return {key: value for key, value in buckets.items() if value}
