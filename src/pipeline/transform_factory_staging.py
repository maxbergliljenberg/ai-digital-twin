import json

from pathlib import Path

import duckdb


STAGING_VIEWS = [
    "production_events",
    "transport_events",
    "supplier_deliveries",
    "customer_orders",
    "disruption_events",
    "other_events"
]


def build_factory_staging(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "factory_staging_schema.sql"
    )

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            schema_path.read_text(
                encoding="utf-8"
            )
        )

        invalid_calendars = connection.execute(
            """
            SELECT COUNT(*)

            FROM factory_staging.runs

            WHERE minutes_per_day IS NULL
               OR minutes_per_day <= 0
               OR operating_days IS NULL
               OR operating_days <= 0
            """
        ).fetchone()[0]

        if invalid_calendars > 0:

            raise ValueError(
                "Invalid simulation calendar"
            )

        raw_events = connection.execute(
            """
            SELECT COUNT(*)

            FROM factory_raw.events
            """
        ).fetchone()[0]

        staging_events = connection.execute(
            """
            SELECT COUNT(*)

            FROM factory_staging.events
            """
        ).fetchone()[0]

        counts = {}

        for view in STAGING_VIEWS:

            counts[view] = connection.execute(
                f"""
                SELECT COUNT(*)

                FROM factory_staging.{view}
                """
            ).fetchone()[0]

        categorized_events = sum(
            counts.values()
        )

        if not (
            raw_events
            == staging_events
            == categorized_events
        ):

            raise ValueError(
                "Staging reconciliation failed"
            )

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return {
        "status": "success",
        "raw_events": raw_events,
        "staging_events": staging_events,
        "categorized_events": categorized_events,
        "event_categories": counts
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

        result = build_factory_staging(
            connection
        )

        print(
            json.dumps(
                result,
                indent=2
            )
        )

        print("\nProduction events:")

        print(
            connection.execute(
                """
                SELECT *

                FROM factory_staging.production_events

                ORDER BY run_id, event_index

                LIMIT 5
                """
            ).df().to_string(index=False)
        )