import json

import pytest

from src.pipeline.export_factory_run import (
    export_factory_run,
    write_json
)

from src.pipeline.validate_factory_raw import (
    validate_factory_run,
    validate_factory_exports
)


@pytest.fixture
def run_folder(tmp_path):

    config = {
        "schema_version": 3
    }

    result = {
        "duration_minutes": 60,

        "events": [
            {
                "time_minutes": 5,
                "event_type": "production_completed",
                "quantity": 1,
                "is_final_line": True
            },
            {
                "time_minutes": 10,
                "event_type": "transport_completed"
            }
        ],

        "metrics": {
            "finished_products": 1,
            "transport_jobs_created": 0,
            "completed_transports": 1,
            "customer_orders": 0
        }
    }

    return export_factory_run(
        config,
        result,
        tmp_path,
        scenario_id="test"
    )


def read_records(folder):

    return [
        json.loads(row)

        for row in (
            folder / "events.jsonl"
        ).read_text(
            encoding="utf-8"
        ).splitlines()
    ]


def write_records(folder, records):

    content = "".join(
        json.dumps(record) + "\n"
        for record in records
    )

    (folder / "events.jsonl").write_text(
        content,
        encoding="utf-8"
    )


def test_valid_factory_run(run_folder):

    report = validate_factory_run(run_folder)

    assert report["status"] == "valid"

    assert report["event_count"] == 2


def test_missing_file(run_folder):

    (run_folder / "config.json").unlink()

    with pytest.raises(
        ValueError,
        match="Missing required file"
    ):

        validate_factory_run(run_folder)


def test_modified_config(run_folder):

    write_json(
        run_folder / "config.json",
        {
            "schema_version": 3,
            "modified": True
        }
    )

    with pytest.raises(
        ValueError,
        match="Configuration hash mismatch"
    ):

        validate_factory_run(run_folder)


def test_wrong_run_id(run_folder):

    records = read_records(run_folder)

    records[0]["run_id"] = "invalid"

    write_records(run_folder, records)

    with pytest.raises(
        ValueError,
        match="Event run ID mismatch"
    ):

        validate_factory_run(run_folder)


def test_invalid_event_index(run_folder):

    records = read_records(run_folder)

    records[1]["event_index"] = 5

    write_records(run_folder, records)

    with pytest.raises(
        ValueError,
        match="Invalid event index"
    ):

        validate_factory_run(run_folder)


def test_non_chronological_events(run_folder):

    records = read_records(run_folder)

    records[1]["event"]["time_minutes"] = 1

    write_records(run_folder, records)

    with pytest.raises(
        ValueError,
        match="Events are not chronological"
    ):

        validate_factory_run(run_folder)


def test_invalid_event_time(run_folder):

    records = read_records(run_folder)

    records[0]["event"]["time_minutes"] = 100

    write_records(run_folder, records)

    with pytest.raises(
        ValueError,
        match="Invalid event time"
    ):

        validate_factory_run(run_folder)


def test_missing_event(run_folder):

    records = read_records(run_folder)

    records.pop()

    write_records(run_folder, records)

    with pytest.raises(
        ValueError,
        match="Event count mismatch"
    ):

        validate_factory_run(run_folder)


def test_metric_mismatch(run_folder):

    path = run_folder / "result.json"

    result = json.loads(
        path.read_text(encoding="utf-8")
    )

    result["metrics"]["finished_products"] = 999

    write_json(path, result)

    with pytest.raises(
        ValueError,
        match="Metric mismatch: finished_products"
    ):

        validate_factory_run(run_folder)


def test_batch_validation(run_folder):

    raw_root = run_folder.parent

    (raw_root / "invalid_run").mkdir()

    (raw_root / ".tmp-incomplete").mkdir()

    report = validate_factory_exports(raw_root)

    assert report["status"] == "failed"

    assert report["total_runs"] == 2

    assert report["valid_runs"] == 1

    assert report["invalid_runs"] == 1