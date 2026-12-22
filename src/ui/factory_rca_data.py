import json
import math

from src.analytics.factory_root_cause import (
    analyze_factory_root_causes
)


REPLAY_METRICS = [

    "finished_products",

    "delivered_units",

    "unfulfilled_units",

    "fill_rate_pct",

    "material_shortage_events",

    "output_blocked_events",

    "completed_transports"
]


def load_saved_factory_scenario(
    connection,
    run_id
):

    row = connection.execute(
        """
        SELECT
            scenario_id,
            duration_minutes,
            config_json,
            result_json

        FROM factory_raw.runs

        WHERE run_id = ?
        """,
        [run_id]
    ).fetchone()

    if row is None:

        raise ValueError(
            "Saved factory simulation not found"
        )

    return {

        "run_id": run_id,

        "scenario_id": row[0],

        "duration_minutes": row[1],

        "config": json.loads(row[2]),

        "stored_result": json.loads(row[3])
    }


def verify_replayed_outcome(
    stored_metrics,
    observed_metrics
):

    for metric in REPLAY_METRICS:

        if (

            metric not in stored_metrics

            or metric not in observed_metrics
        ):

            raise ValueError(
                f"Missing replay metric: {metric}"
            )

        expected = stored_metrics[metric]

        actual = observed_metrics[metric]

        if expected is None or actual is None:

            equal = (

                expected is None

                and actual is None
            )

        else:

            equal = math.isclose(

                expected,

                actual,

                rel_tol=1e-9,

                abs_tol=1e-6
            )

        if not equal:

            raise ValueError(

                f"Simulation replay mismatch: "

                f"{metric}, "

                f"stored={expected}, "

                f"replayed={actual}"
            )


def analyze_saved_factory_scenario(
    scenario,
    max_candidates=20
):

    report = analyze_factory_root_causes(

        scenario["config"],

        duration_minutes=scenario[
            "duration_minutes"
        ],

        max_candidates=max_candidates
    )

    verify_replayed_outcome(

        scenario["stored_result"]["metrics"],

        report["observed_outcome"]
    )

    return {

        **report,

        "run_id":
            scenario["run_id"],

        "scenario_id":
            scenario["scenario_id"],

        "replay_verified": True
    }