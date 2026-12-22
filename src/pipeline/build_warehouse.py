from pathlib import Path

import duckdb


def build_warehouse(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "warehouse_schema.sql"
    )

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            schema_path.read_text(encoding="utf-8")
        )

        operations_path = schema_path.with_name(
            "warehouse_operations.sql"
        )

        connection.execute(
            operations_path.read_text(encoding="utf-8")
        )

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    database_path = (
        project_root
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    with duckdb.connect(str(database_path)) as connection:

        build_warehouse(connection)

        tables = [
            "dim_run",
            "dim_line",
            "dim_day",
            "fact_production_events",
            "fact_customer_orders",
            "fact_supplier_deliveries",
            "fact_transport_events"
        ]

        for table in tables:

            count = connection.execute(
                f"SELECT COUNT(*) FROM warehouse.{table}"
            ).fetchone()[0]

            print(f"{table}: {count}")

        result = connection.execute(
            """
            SELECT
                r.run_id,
                r.scenario_id,
                SUM(f.quantity) AS produced_units

            FROM warehouse.fact_production_events AS f

            JOIN warehouse.dim_run AS r
                ON f.run_id = r.run_id

            JOIN warehouse.dim_line AS l
                ON f.line_key = l.line_key

            WHERE f.event_type = 'production_completed'
              AND l.is_final_line = TRUE

            GROUP BY r.run_id, r.scenario_id

            ORDER BY r.scenario_id
            """
        ).df()

        print(result.to_string(index=False))