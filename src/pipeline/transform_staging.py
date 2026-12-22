from pathlib import Path

import duckdb


def create_staging_views(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "staging_schema.sql"
    )

    connection.execute(
        schema_path.read_text(encoding="utf-8")
    )


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    database_path = (
        project_root
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    with duckdb.connect(str(database_path)) as connection:

        create_staging_views(connection)

        count = connection.execute(
            "SELECT COUNT(*) FROM staging.events"
        ).fetchone()[0]

        print(f"Staging events: {count}")

        result = connection.execute(
            """
            SELECT
                run_id,
                scenario_id,
                SUM(quantity) AS produced_units
            FROM staging.events
            WHERE event_type = 'production_completed'
              AND is_final_line = TRUE
            GROUP BY run_id, scenario_id
            ORDER BY scenario_id
            """
        ).df()

        print(result.to_string(index=False))