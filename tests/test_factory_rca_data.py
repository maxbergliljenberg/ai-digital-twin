import json

import duckdb
import pytest

from src.ui.factory_rca_data import (

    REPLAY_METRICS,

    load_saved_factory_scenario,

    verify_replayed_outcome,

    analyze_saved_factory_scenario
)


@pytest.fixture
def metrics():

    return {

        "finished_products": 1724,

        "delivered_units": 1744,

        "unfulfilled_units": 56,

        "fill_rate_pct": 96.8888888889,

        "material_shortage_events": 0,

        "output_blocked_events": 500,

        "completed_transports": 1000
    }


def test_load_saved_scenario(metrics):

    with duckdb.connect(":memory:") as connection:

        connection.execute(
            """
            CREATE SCHEMA factory_raw;

            CREATE TABLE factory_raw.runs (

                run_id VARCHAR,

                scenario_id VARCHAR,

                duration_minutes DOUBLE,

                config_json JSON,

                result_json JSON
            )
            """
        )

        connection.execute(
            """
            INSERT INTO factory_raw.runs

            VALUES (

                ?, ?, ?,

                CAST(? AS JSON),

                CAST(? AS JSON)
            )
            """,
            [

                "RUN_01",

                "disruption_test",

                10080,

                json.dumps({
                    "schema_version": 3
                }),

                json.dumps({
                    "metrics": metrics
                })
            ]
        )

        result = load_saved_factory_scenario(

            connection,

            "RUN_01"
        )

        assert result["scenario_id"] == (
            "disruption_test"
        )

        assert result["duration_minutes"] == 10080

        assert result["stored_result"][
            "metrics"
        ] == metrics


def test_replay_matches(metrics):

    verify_replayed_outcome(

        metrics,

        metrics.copy()
    )


def test_replay_mismatch(metrics):

    modified = metrics.copy()

    modified["finished_products"] = 999

    with pytest.raises(

        ValueError,

        match="Simulation replay mismatch"

    ):

        verify_replayed_outcome(

            metrics,

            modified
        )


def test_missing_replay_metric(metrics):

    modified = metrics.copy()

    modified.pop("delivered_units")

    with pytest.raises(

        ValueError,

        match="Missing replay metric"

    ):

        verify_replayed_outcome(

            metrics,

            modified
        )


def test_missing_fill_rate(metrics):

    metrics["fill_rate_pct"] = None

    verify_replayed_outcome(

        metrics,

        metrics.copy()
    )


def test_saved_scenario_analysis(
    monkeypatch,
    metrics
):

    scenario = {

        "run_id": "RUN_01",

        "scenario_id": "disruption_test",

        "duration_minutes": 10080,

        "config": {
            "schema_version": 3
        },

        "stored_result": {

            "metrics": metrics
        }
    }

    def fake_analysis(

        config,

        duration_minutes,

        max_candidates

    ):

        assert duration_minutes == 10080

        assert max_candidates == 20

        return {

            "status": "success",

            "observed_outcome": metrics
        }

    monkeypatch.setattr(

        "src.ui.factory_rca_data."
        "analyze_factory_root_causes",

        fake_analysis
    )

    result = analyze_saved_factory_scenario(
        scenario
    )

    assert result["replay_verified"] is True

    assert result["run_id"] == "RUN_01"