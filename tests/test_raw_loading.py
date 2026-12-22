import duckdb

from src.pipeline.export_raw import export_scenario
from src.pipeline.load_raw import (
    create_raw_tables,
    load_run
)


def test_idempotent_loading(tmp_path):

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

        assert load_run(connection, directory) == "loaded"
        assert load_run(connection, directory) == "skipped"

        count = connection.execute(
            "SELECT COUNT(*) FROM raw.events"
        ).fetchone()[0]

        assert count == 6