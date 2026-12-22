import duckdb

from src.analytics.finance import create_financial_model


def test_financial_kpis():

    assumptions = {
        "currency": "SEK",
        "selling_price_per_unit": 1500,
        "standard_material_cost_per_unit": 400,
        "standard_production_cost_per_unit": 400,
        "standard_logistics_cost_per_unit": 100
    }

    with duckdb.connect(":memory:") as connection:

        connection.execute(
            """
            CREATE SCHEMA analytics;

            CREATE TABLE analytics.scenario_kpis (
                run_id VARCHAR,
                scenario_id VARCHAR,
                produced_units DOUBLE,
                delivered_units DOUBLE
            );

            INSERT INTO analytics.scenario_kpis
            VALUES ('RUN_01', 'test', 3, 2);
            """
        )

        create_financial_model(connection, assumptions)

        result = connection.execute(
            """
            SELECT
                revenue,
                standard_cogs,
                standard_gross_profit,
                standard_gross_margin_pct

            FROM analytics.financial_kpis
            """
        ).fetchone()

        assert result == (3000, 1800, 1200, 40)