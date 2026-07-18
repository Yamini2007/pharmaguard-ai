from app.services.analytics import bayesian_confidence, build_metrics, calculate_prr, calculate_ror, information_component, severity_prediction


def test_disproportionality_metrics_detect_elevated_signal():
    assert calculate_prr(30, 70, 10, 190) > 2
    assert calculate_ror(30, 70, 10, 190) > 2
    assert information_component(30, 70, 10, 190) > 0
    assert bayesian_confidence(30, 70, 10, 190) > 80
    assert build_metrics(30, 70, 10, 190).signal_positive


def test_sparse_cells_are_finite_and_safe():
    metrics = build_metrics(0, 0, 0, 0)
    assert metrics.prr > 0
    assert metrics.ror > 0


def test_known_high_severity_outcome():
    assert severity_prediction("Cardiac arrest", 1, 1) >= 90
