from pathlib import Path

import duckdb


def create_kpi_views(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "kpi_schema.sql"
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

        create_kpi_views(connection)

        result = connection.execute(
            """
            SELECT *
            FROM analytics.scenario_kpis
            ORDER BY scenario_id
            """
        ).df()

        print(result.to_string(index=False))