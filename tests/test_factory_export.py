import hashlib
import json

from copy import deepcopy

import pytest

from src.pipeline.export_factory_run import (
    export_factory_run
)


@pytest.fixture
def config():

    return {
        "schema_version": 3,
        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 60
        }
    }


@pytest.fixture
def result():

    return {
        "duration_minutes": 60,
        "events": [
            {
                "time_minutes": 5,
                "event_type": "production_completed",
                "quantity": 1
            },
            {
                "time_minutes": 10,
                "event_type": "transport_completed",
                "quantity": 1
            }
        ],
        "metrics": {
            "finished_products": 1
        },
        "inventory": {},
        "trucks": {},
        "transport_jobs": {}
    }


def test_export_files(tmp_path, config, result):

    folder = export_factory_run(
        config, result, tmp_path
    )

    assert {
        path.name
        for path in folder.iterdir()
    } == {
        "config.json",
        "economics.json",
        "events.jsonl",
        "result.json",
        "metadata.json"
    }

    metadata = json.loads(
        (folder / "metadata.json").read_text(
            encoding="utf-8"
        )
    )

    records = [
        json.loads(line)

        for line in (
            folder / "events.jsonl"
        ).read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    assert metadata["event_count"] == 2

    assert metadata["run_id"] == folder.name

    assert [r["event_index"] for r in records] == [1, 2]

    assert [r["event"] for r in records] == result["events"]

    assert all(
        r["run_id"] == folder.name
        for r in records
    )

    snapshot = json.loads(
        (folder / "result.json").read_text(
            encoding="utf-8"
        )
    )

    assert snapshot["metrics"] == result["metrics"]
    assert "events" not in snapshot


def test_config_hash(tmp_path, config, result):

    folder = export_factory_run(
        config, result, tmp_path
    )

    metadata = json.loads(
        (folder / "metadata.json").read_text(
            encoding="utf-8"
        )
    )

    expected_hash = hashlib.sha256(
        (folder / "config.json").read_bytes()
    ).hexdigest()

    assert metadata["config_hash"] == expected_hash


def test_unique_runs(tmp_path, config, result):

    first = export_factory_run(
        config, result, tmp_path
    )

    second = export_factory_run(
        config, result, tmp_path
    )

    assert first != second

    assert first.exists()
    assert second.exists()


def test_export_does_not_modify_inputs(
    tmp_path, config, result
):

    original_config = deepcopy(config)
    original_result = deepcopy(result)

    export_factory_run(
        config, result, tmp_path
    )

    assert config == original_config
    assert result == original_result


def test_non_chronological_events(
    tmp_path, config, result
):

    result["events"].reverse()

    with pytest.raises(
        ValueError,
        match="Events are not chronological"
    ):

        export_factory_run(
            config, result, tmp_path
        )


def test_invalid_event_time(
    tmp_path, config, result
):

    result["events"][0]["time_minutes"] = 100

    with pytest.raises(
        ValueError,
        match="Invalid event time"
    ):

        export_factory_run(
            config, result, tmp_path
        )


def test_invalid_scenario_id(
    tmp_path, config, result
):

    with pytest.raises(
        ValueError,
        match="Invalid scenario ID"
    ):

        export_factory_run(
            config,
            result,
            tmp_path,
            scenario_id=""
        )


def test_failed_export_cleanup(
    tmp_path, config, result
):

    result["events"][0]["invalid_value"] = object()

    with pytest.raises(TypeError):

        export_factory_run(
            config, result, tmp_path
        )

    assert list(tmp_path.iterdir()) == []