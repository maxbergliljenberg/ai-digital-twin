import pandas as pd


COMPARISON_METRICS = {

    "finished_products":
        "Finished products",

    "delivered_units":
        "Delivered units",

    "unfulfilled_units":
        "Unfulfilled units",

    "fill_rate_pct":
        "Fill rate (%)",

    "completed_transports":
        "Completed transports",

    "cross_area_transports":
        "Cross-area transports",

    "material_shortage_events":
        "Material shortage events",

    "output_blocked_events":
        "Output blocked events"
}


def load_factory_history(connection):

    return connection.execute(
        """
        SELECT
            k.*,
            r.created_at_utc,
            r.config_hash

        FROM factory_analytics.scenario_kpis AS k

        JOIN factory_warehouse.dim_run AS r

            ON k.run_id = r.run_id

        ORDER BY
            r.created_at_utc DESC,
            k.run_id
        """
    ).df()


def load_factory_run_details(
    connection,
    run_id
):

    daily = connection.execute(
        """
        SELECT *

        FROM factory_analytics.daily_line_production

        WHERE run_id = ?

        ORDER BY simulation_day, line_id
        """,
        [run_id]
    ).df()

    trucks = connection.execute(
        """
        SELECT *

        FROM factory_analytics.truck_performance

        WHERE run_id = ?

        ORDER BY truck_id
        """,
        [run_id]
    ).df()

    jobs = connection.execute(
        """
        SELECT
            job_status,
            COUNT(*) AS jobs

        FROM factory_analytics.transport_jobs

        WHERE run_id = ?

        GROUP BY job_status

        ORDER BY job_status
        """,
        [run_id]
    ).df()

    return {
        "daily": daily,
        "trucks": trucks,
        "jobs": jobs
    }


def compare_factory_runs(
    history,
    reference_id,
    alternative_id
):

    if reference_id == alternative_id:

        raise ValueError(
            "Select two different simulation runs"
        )

    reference = history.loc[
        history["run_id"] == reference_id
    ]

    alternative = history.loc[
        history["run_id"] == alternative_id
    ]

    if reference.empty or alternative.empty:

        raise ValueError(
            "Simulation run not found"
        )

    reference = reference.iloc[0]

    alternative = alternative.iloc[0]

    rows = []

    for metric, label in COMPARISON_METRICS.items():

        reference_value = reference[metric]

        alternative_value = alternative[metric]

        rows.append({

            "metric": label,

            "reference": reference_value,

            "alternative": alternative_value,

            "difference": (
                alternative_value
                - reference_value
            ),

            "difference_unit": (
                "pp"
                if metric == "fill_rate_pct"
                else "count"
            )

        })

    return pd.DataFrame(rows)