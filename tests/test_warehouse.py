import duckdb

from src.pipeline.export_raw import export_scenario
from src.pipeline.load_raw import create_raw_tables, load_run
from src.pipeline.transform_staging import create_staging_views
from src.pipeline.build_warehouse import build_warehouse


def test_production_warehouse(tmp_path):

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
                },
                {
                    "line_id": "LINE_02",
                    "cycle_time_minutes": 6,
                    "material_per_unit": 1,
                    "input_buffer_capacity": 20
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
        build_warehouse(connection)

        line_count = connection.execute(
            "SELECT COUNT(*) FROM warehouse.dim_line"
        ).fetchone()[0]

        produced = connection.execute(
            """
            SELECT SUM(f.quantity)

            FROM warehouse.fact_production_events AS f

            JOIN warehouse.dim_line AS l
                ON f.line_key = l.line_key

            WHERE f.event_type = 'production_completed'
              AND l.is_final_line = TRUE
            """
        ).fetchone()[0]

        assert line_count == 2
        assert produced == 4

def test_operations_warehouse(tmp_path):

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
            "initial_raw_material": 10,
            "initial_finished_goods": 2
        },
        "transport": {
            "number_of_forklifts": 1,
            "capacity_per_trip": 2,
            "trip_duration_minutes": 5,
            "line_buffer_capacity": 4
        },
        "supplier": {
            "delivery_quantity": 4,
            "delivery_interval_minutes": 15
        },
        "customer": {
            "order_quantity": 3,
            "order_interval_minutes": 15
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
        build_warehouse(connection)

        orders = connection.execute(
            """
            SELECT COUNT(*), SUM(ordered_quantity)
            FROM warehouse.fact_customer_orders
            """
        ).fetchone()

        deliveries = connection.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_supplier_deliveries
            """
        ).fetchone()[0]

        transports = connection.execute(
            """
            SELECT COUNT(*)
            FROM warehouse.fact_transport_events
            WHERE event_type = 'transport_completed'
            """
        ).fetchone()[0]

        assert orders == (2, 6)
        assert deliveries == 2
        assert transports > 0