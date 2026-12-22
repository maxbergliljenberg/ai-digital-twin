import json

from pathlib import Path

import duckdb


FACT_TABLES = {

    "fact_production_events":
        "production_events",

    "fact_transport_events":
        "transport_events",

    "fact_supplier_deliveries":
        "supplier_deliveries",

    "fact_customer_orders":
        "customer_orders",

    "fact_disruption_events":
        "disruption_events",

    "fact_other_events":
        "other_events"
}


def build_factory_facts(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "factory_warehouse_facts.sql"
    )

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            schema_path.read_text(
                encoding="utf-8"
            )
        )

        counts = {}

        for fact, staging in FACT_TABLES.items():

            connection.execute(
                f"""
                INSERT INTO factory_warehouse.{fact}

                BY NAME

                SELECT *

                FROM factory_staging.{staging}

                ON CONFLICT DO NOTHING
                """
            )

            fact_count = connection.execute(
                f"""
                SELECT COUNT(*)

                FROM factory_warehouse.{fact}
                """
            ).fetchone()[0]

            staging_count = connection.execute(
                f"""
                SELECT COUNT(*)

                FROM factory_staging.{staging}
                """
            ).fetchone()[0]

            if fact_count != staging_count:

                raise ValueError(
                    f"Fact reconciliation failed: {fact}"
                )

            counts[fact] = fact_count

        staging_events = connection.execute(
            """
            SELECT COUNT(*)

            FROM factory_staging.events
            """
        ).fetchone()[0]

        warehouse_events = sum(
            counts.values()
        )

        if warehouse_events != staging_events:

            raise ValueError(
                "Warehouse event reconciliation failed"
            )

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return {
        "status": "success",
        "staging_events": staging_events,
        "warehouse_events": warehouse_events,
        "fact_tables": counts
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

        result = build_factory_facts(connection)

        print(json.dumps(result, indent=2))

        print("\nProduction summary:")

        production = connection.execute(
            """
            SELECT
                r.scenario_id,
                r.run_id,
                l.line_id,

                SUM(f.quantity) AS produced_units

            FROM factory_warehouse.fact_production_events AS f

            JOIN factory_warehouse.dim_line AS l

                ON f.run_id = l.run_id
                AND f.line_id = l.line_id

            JOIN factory_warehouse.dim_run AS r

                ON f.run_id = r.run_id

            WHERE f.event_type = 'production_completed'

            GROUP BY
                r.scenario_id,
                r.run_id,
                l.line_id

            ORDER BY
                r.run_id,
                l.line_id
            """
        ).df()

        print(
            production.to_string(index=False)
        )