"""Temporary failure used to observe pull-request CI behavior."""


def test_ci_learning_experiment_reports_failure():
    """Deliberately fail so GitHub Actions shows a failed backend check."""
    assert False, "Temporary CI learning experiment: deliberate failure"
