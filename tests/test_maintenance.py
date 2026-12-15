from unittest.mock import MagicMock, patch

from kopia_exporter import refresh_maintenance
from kopia_exporter.metrics import Metrics

MAINTENANCE_JSON = {
    "owner": "root@backup-host",
    "schedule": {
        "runs": {
            "full-rewrite-contents": [
                {
                    "start": "2026-12-14T15:56:27.083795143+01:00",
                    "end": "2026-12-14T16:00:04.990737808+01:00",
                    "error": "failed to rewrite 1 contents",
                },
                {
                    "start": "2026-11-21T15:54:00+01:00",
                    "end": "2026-11-21T15:55:00+01:00",
                    "success": True,
                },
            ],
            "snapshot-gc": [
                {
                    "start": "2026-12-14T15:55:45.77569799+01:00",
                    "end": "2026-12-14T15:56:20.69890424+01:00",
                    "success": True,
                }
            ],
            "cleanup-logs": [],
        }
    },
}


def sample(metrics, name, task):
    return metrics.registry.get_sample_value(name, {"task": task})


def test_failed_last_run_reports_zero_and_keeps_last_success_time():
    m = Metrics(default_registry=False)
    m.update_maintenance(MAINTENANCE_JSON)

    assert sample(m, "kopia_maintenance_last_run_success", "full-rewrite-contents") == 0
    assert sample(m, "kopia_maintenance_last_run_timestamp_seconds", "full-rewrite-contents") == 1797260404.990737
    assert sample(m, "kopia_maintenance_last_success_timestamp_seconds", "full-rewrite-contents") == 1795272900.0


def test_successful_last_run_reports_one():
    m = Metrics(default_registry=False)
    m.update_maintenance(MAINTENANCE_JSON)

    assert sample(m, "kopia_maintenance_last_run_success", "snapshot-gc") == 1
    assert sample(m, "kopia_maintenance_last_success_timestamp_seconds", "snapshot-gc") == 1797260180.698904


def test_task_without_runs_is_skipped():
    m = Metrics(default_registry=False)
    m.update_maintenance(MAINTENANCE_JSON)

    assert sample(m, "kopia_maintenance_last_run_success", "cleanup-logs") is None


def test_task_never_succeeded_has_no_success_timestamp():
    m = Metrics(default_registry=False)
    m.update_maintenance(
        {"schedule": {"runs": {"full-delete-blobs": [{"start": "2026-12-14T15:56:27+01:00", "end": "2026-12-14T15:57:27+01:00", "error": "x"}]}}}
    )

    assert sample(m, "kopia_maintenance_last_run_success", "full-delete-blobs") == 0
    assert sample(m, "kopia_maintenance_last_success_timestamp_seconds", "full-delete-blobs") is None


@patch("subprocess.run")
def test_refresh_maintenance_runs_kopia_with_config_file(run):
    run.return_value = MagicMock(returncode=0, stdout=b'{"schedule": {"runs": {}}}', stderr=b"")

    assert refresh_maintenance("/cfg/repository.config") == {"schedule": {"runs": {}}}
    assert run.call_args[0][0] == "kopia maintenance info --json --config-file /cfg/repository.config"


@patch("subprocess.run")
def test_refresh_maintenance_returns_none_on_bad_output(run):
    run.return_value = MagicMock(returncode=1, stdout=b"", stderr=b"boom")

    assert refresh_maintenance("") is None
