import duckdb

from src.pipeline.export_raw import export_scenario
from src.pipeline.load_raw import create_raw_tables, load_run
from src.pipeline.transform_staging import create_staging_views
from src.pipeline.build_warehouse import build_warehouse
from src.analytics.kpis import create_kpi_views


def test_scenario_kpis(tmp_path):

    config = {
        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 24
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
            "initial_raw_material": 10,
            "initial_finished_goods": 2
        },
        "customer": {
            "order_quantity": 5,
            "order_interval_minutes": 12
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
        build_warehouse(connection)
        create_kpi_views(connection)

        result = connection.execute(
            """
            SELECT
                produced_units,
                ordered_units,
                delivered_units,
                unfulfilled_units,
                fill_rate_pct

            FROM analytics.scenario_kpis
            """
        ).fetchone()

        assert result == (4, 10, 6, 4, 60)