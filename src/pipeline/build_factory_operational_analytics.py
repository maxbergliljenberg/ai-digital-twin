import json

from pathlib import Path

import duckdb


def validate_operational_analytics(connection):

    mismatches = connection.execute(
        """
        WITH production AS (

            SELECT
                run_id,
                SUM(finished_products) AS finished_products

            FROM factory_analytics.daily_line_production

            GROUP BY run_id

        ),

        jobs AS (

            SELECT
                run_id,

                COUNT(*) FILTER (
                    WHERE created_at_minutes IS NOT NULL
                ) AS created_jobs,

                COUNT(*) FILTER (
                    WHERE delivered_at_minutes IS NOT NULL
                ) AS completed_jobs

            FROM factory_analytics.transport_jobs

            GROUP BY run_id

        ),

        trucks AS (

            SELECT
                run_id,

                SUM(completed_jobs) AS completed_jobs,

                SUM(cross_area_jobs) AS cross_area_jobs

            FROM factory_analytics.truck_performance

            GROUP BY run_id

        )


        SELECT COUNT(*)

        FROM factory_analytics.scenario_kpis AS k

        LEFT JOIN production AS p
            ON k.run_id = p.run_id

        LEFT JOIN jobs AS j
            ON k.run_id = j.run_id

        LEFT JOIN trucks AS t
            ON k.run_id = t.run_id

        WHERE

            k.finished_products
                <> COALESCE(p.finished_products, 0)

            OR k.transport_jobs_created
                <> COALESCE(j.created_jobs, 0)

            OR k.completed_transports
                <> COALESCE(j.completed_jobs, 0)

            OR k.completed_transports
                <> COALESCE(t.completed_jobs, 0)

            OR k.cross_area_transports
                <> COALESCE(t.cross_area_jobs, 0)
        """
    ).fetchone()[0]

    if mismatches != 0:

        raise ValueError(
            "Operational KPI reconciliation failed"
        )

    invalid_times = connection.execute(
        """
        SELECT COUNT(*)

        FROM factory_analytics.transport_jobs

        WHERE queue_wait_minutes < 0

           OR delivery_duration_minutes < 0

           OR full_job_duration_minutes < 0
        """
    ).fetchone()[0]

    if invalid_times != 0:

        raise ValueError(
            "Invalid transport duration"
        )


def build_operational_analytics(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "factory_operational_analytics.sql"
    )

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            schema_path.read_text(
                encoding="utf-8"
            )
        )

        validate_operational_analytics(
            connection
        )

        report = {}

        for view in [

            "daily_line_production",

            "transport_jobs",

            "truck_performance"

        ]:

            report[view] = connection.execute(
                f"""
                SELECT COUNT(*)

                FROM factory_analytics.{view}
                """
            ).fetchone()[0]

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return {
        "status": "success",
        **report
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

        result = build_operational_analytics(
            connection
        )

        print(json.dumps(result, indent=2))

        print("\nTruck performance:")

        print(
            connection.execute(
                """
                SELECT
                    run_id,
                    truck_id,
                    completed_jobs,
                    cross_area_jobs,
                    recorded_busy_minutes,

                    ROUND(
                        avg_queue_wait_minutes, 2
                    ) AS avg_wait_minutes

                FROM factory_analytics.truck_performance

                ORDER BY run_id, truck_id
                """
            ).df().to_string(index=False)
        )

        print("\nDaily final assembly production:")

        print(
            connection.execute(
                """
                SELECT
                    run_id,
                    day_name,
                    line_id,
                    finished_products

                FROM factory_analytics.daily_line_production

                WHERE role = 'assembly'

                ORDER BY run_id, simulation_day
                """
            ).df().to_string(index=False)
        )