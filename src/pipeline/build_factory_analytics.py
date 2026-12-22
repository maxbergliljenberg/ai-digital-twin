import json
import math

from pathlib import Path

import duckdb


VALIDATED_METRICS = [

    "finished_products",
    "material_shortage_events",
    "output_blocked_events",

    "transport_jobs_created",
    "completed_transports",
    "cross_area_transports",

    "scheduled_deliveries",
    "cancelled_deliveries",
    "scheduled_material",
    "received_material",

    "customer_orders",
    "ordered_units",
    "delivered_units",
    "unfulfilled_units",

    "fill_rate_pct",
    "fulfilled_orders_pct"
]


def values_match(actual, expected):

    if actual is None or expected is None:

        return actual is None and expected is None

    return math.isclose(
        actual,
        expected,
        rel_tol=1e-9,
        abs_tol=1e-6
    )


def validate_scenario_kpis(connection):

    cursor = connection.execute(
        """
        SELECT
            k.*,
            r.result_json

        FROM factory_analytics.scenario_kpis AS k

        JOIN factory_raw.runs AS r

            ON k.run_id = r.run_id
        """
    )

    columns = [
        column[0]
        for column in cursor.description
    ]

    rows = cursor.fetchall()

    expected_runs = connection.execute(
        """
        SELECT COUNT(*)

        FROM factory_warehouse.dim_run
        """
    ).fetchone()[0]

    if len(rows) != expected_runs:

        raise ValueError(
            "Analytics run count mismatch"
        )

    checks = 0

    for row in rows:

        record = dict(zip(columns, row))

        stored_result = json.loads(
            record["result_json"]
        )

        expected_metrics = stored_result["metrics"]

        for metric in VALIDATED_METRICS:

            if metric not in expected_metrics:

                raise ValueError(
                    f"Missing expected metric: {metric}"
                )

            actual = record[metric]

            expected = expected_metrics[metric]

            if not values_match(
                actual,
                expected
            ):

                raise ValueError(
                    f"KPI mismatch: {metric}, "
                    f"run_id={record['run_id']}, "
                    f"SQL={actual}, "
                    f"simulation={expected}"
                )

            checks += 1

    return {
        "runs_validated": len(rows),
        "kpi_checks": checks
    }


def build_factory_analytics(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "factory_analytics_schema.sql"
    )

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            schema_path.read_text(
                encoding="utf-8"
            )
        )

        validation = validate_scenario_kpis(
            connection
        )

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return {
        "status": "success",
        **validation
    }


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    database_path = (
        project_root
        / "data"
        / "factory"
        / "factory_twin.duckdb"
    )

    with duckdb.connect(
        str(database_path)
    ) as connection:

        result = build_factory_analytics(
            connection
        )

        print(json.dumps(result, indent=2))

        print("\nFactory scenario KPIs:")

        print(
            connection.execute(
                """
                SELECT *

                FROM factory_analytics.scenario_kpis

                ORDER BY scenario_id, run_id
                """
            ).df().to_string(index=False)
        )