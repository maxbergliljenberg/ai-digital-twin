import json

from pathlib import Path

import duckdb


DIMENSIONS = [
    "dim_run",
    "dim_line",
    "dim_truck",
    "dim_material",
    "dim_location",
    "dim_day"
]


def build_factory_dimensions(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "factory_warehouse_dimensions.sql"
    )

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            schema_path.read_text(
                encoding="utf-8"
            )
        )

        counts = {}

        for dimension in DIMENSIONS:

            counts[dimension] = connection.execute(
                f"""
                SELECT COUNT(*)

                FROM factory_warehouse.{dimension}
                """
            ).fetchone()[0]

        incomplete_runs = connection.execute(
            """
            SELECT COUNT(*)

            FROM factory_warehouse.dim_run AS r

            WHERE NOT EXISTS (

                SELECT 1

                FROM factory_warehouse.dim_line AS l

                WHERE l.run_id = r.run_id

            )

            OR NOT EXISTS (

                SELECT 1

                FROM factory_warehouse.dim_truck AS t

                WHERE t.run_id = r.run_id

            )

            OR NOT EXISTS (

                SELECT 1

                FROM factory_warehouse.dim_material AS m

                WHERE m.run_id = r.run_id

            )

            OR NOT EXISTS (

                SELECT 1

                FROM factory_warehouse.dim_location AS l

                WHERE l.run_id = r.run_id

            )

            OR NOT EXISTS (

                SELECT 1

                FROM factory_warehouse.dim_day AS d

                WHERE d.run_id = r.run_id

            )
            """
        ).fetchone()[0]

        if incomplete_runs > 0:

            raise ValueError(
                "Incomplete warehouse dimensions"
            )

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return {
        "status": "success",
        **counts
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

        result = build_factory_dimensions(
            connection
        )

        print(
            json.dumps(
                result,
                indent=2
            )
        )

        print("\nProduction lines:")

        print(
            connection.execute(
                """
                SELECT
                    r.scenario_id,
                    l.line_id,
                    l.role,
                    l.zone,
                    l.cycle_time_seconds

                FROM factory_warehouse.dim_line AS l

                JOIN factory_warehouse.dim_run AS r

                    ON l.run_id = r.run_id

                ORDER BY r.run_id, l.line_id
                """
            ).df().to_string(index=False)
        )