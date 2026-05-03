"""Pytest fixtures."""
import pytest


@pytest.fixture
def sample_config():
    return {
        "project_name": "Test",
        "test_execution": {"parallel_workers": 2},
        "test_generation": {
            "boundary_enabled": True,
            "exception_enabled": True,
            "fault_injection_enabled": True,
            "robustness_enabled": True,
        },
        "feedback": {"max_iterations": 1, "optimize_coverage_target": 99.0},
    }
