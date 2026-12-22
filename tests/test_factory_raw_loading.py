import duckdb
import pytest

from src.pipeline.export_factory_run import (
    export_factory_run,
    write_json
)

from src.pipeline.load_factory_raw import (
    load_factory_runs
)


@pytest.fixture
def connection():

    with duckdb.connect(":memory:") as connection:

        yield connection


@pytest.fixture
def sample_run(tmp_path):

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
            }
        ],

        "metrics": {
            "finished_products": 1,
            "transport_jobs_created": 0,
            "completed_transports": 0,
            "customer_orders": 0
        }
    }

    return export_factory_run(
        config,
        result,
        tmp_path,
        scenario_id="reference"
    )


def test_load_factory_run(
    connection,
    sample_run
):

    report = load_factory_runs(
        connection,
        sample_run.parent
    )

    assert report["loaded_runs"] == 1

    assert report["total_runs"] == 1

    assert report["total_events"] == 1


def test_event_payload(
    connection,
    sample_run
):

    load_factory_runs(
        connection,
        sample_run.parent
    )

    event = connection.execute(
        """
        SELECT
            event_type,
            time_minutes,
            CAST(
                json_extract(event_json, '$.quantity')
                AS INTEGER
            )

        FROM factory_raw.events
        """
    ).fetchone()

    assert event == (
        "production_completed",
        5.0,
        1
    )


def test_idempotent_loading(
    connection,
    sample_run
):

    load_factory_runs(
        connection,
        sample_run.parent
    )

    report = load_factory_runs(
        connection,
        sample_run.parent
    )

    assert report["loaded_runs"] == 0

    assert report["skipped_runs"] == 1

    assert report["total_events"] == 1


def test_invalid_run_blocks_loading(
    connection,
    sample_run
):

    (
        sample_run.parent / "invalid_run"
    ).mkdir()

    with pytest.raises(
        ValueError,
        match="Raw data validation failed"
    ):

        load_factory_runs(
            connection,
            sample_run.parent
        )


def test_modified_loaded_run(
    connection,
    sample_run
):

    load_factory_runs(
        connection,
        sample_run.parent
    )

    write_json(
        sample_run / "economics.json",
        {"modified": True}
    )

    with pytest.raises(
        ValueError,
        match="Previously loaded run has been modified"
    ):

        load_factory_runs(
            connection,
            sample_run.parent
        )

    count = connection.execute(
        """
        SELECT COUNT(*)
        FROM factory_raw.events
        """
    ).fetchone()[0]

    assert count == 1


def test_empty_raw_directory(
    connection,
    tmp_path
):

    with pytest.raises(
        ValueError,
        match="Raw data validation failed"
    ):

        load_factory_runs(
            connection,
            tmp_path
        )