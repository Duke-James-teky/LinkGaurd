"""Metrics registry safety tests."""

from app.core.metrics import Metrics


def test_metrics_escape_untrusted_path_label_content():
    metrics = Metrics()
    metrics.observe(
        method="GET",
        path='/unexpected"\nlinkguard_forged_metric 1',
        status=404,
        duration=0.01,
    )

    output = metrics.render()
    request_lines = [
        line for line in output.splitlines() if line.startswith("linkguard_http_requests_total{")
    ]

    assert len(request_lines) == 1
    assert r'path="/unexpected\"\nlinkguard_forged_metric 1"' in request_lines[0]
    assert "linkguard_forged_metric 1" not in output.splitlines()
