import duckdb

from src.pipeline.export_raw import export_scenario
from src.pipeline.load_raw import create_raw_tables, load_run
from src.pipeline.transform_staging import create_staging_views


def test_staging_transformation(tmp_path):

    config = {
        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 30
        },
        "production": {
            "lines": [
                {
                    "line_id": "LINE_01",
                    "cycle_time_minutes": 5,
                    "material_per_unit": 1
                }
            ]
        },
        "inventory": {
            "initial_raw_material": 100
        }
    }

    directory = export_scenario(
        "test",
        config,
        tmp_path
    )

    with duckdb.connect(":memory:") as connection:

        create_raw_tables(connection)
        load_run(connection, directory)
        create_staging_views(connection)

        count = connection.execute(
            "SELECT COUNT(*) FROM staging.events"
        ).fetchone()[0]

        event = connection.execute(
            """
            SELECT
                line_id,
                is_final_line,
                simulation_day,
                forklift_id
            FROM staging.events
            ORDER BY event_sequence
            LIMIT 1
            """
        ).fetchone()

        assert count == 6

        assert event == (
            "LINE_01",
            True,
            1,
            None
        )