CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS analytics.financial_assumptions (

    assumption_id VARCHAR PRIMARY KEY,

    currency VARCHAR NOT NULL,

    selling_price_per_unit DOUBLE NOT NULL,

    standard_material_cost_per_unit DOUBLE NOT NULL,

    standard_production_cost_per_unit DOUBLE NOT NULL,

    standard_logistics_cost_per_unit DOUBLE NOT NULL

);


CREATE OR REPLACE VIEW analytics.financial_kpis AS

WITH unit_costs AS (

    SELECT
        *,

        standard_material_cost_per_unit
        + standard_production_cost_per_unit
        + standard_logistics_cost_per_unit
            AS standard_cost_per_unit

    FROM analytics.financial_assumptions

)

SELECT
    k.run_id,
    k.scenario_id,
    a.assumption_id,
    a.currency,
    k.produced_units,
    k.delivered_units,

    a.selling_price_per_unit,

    a.standard_cost_per_unit,

    ROUND(
        k.delivered_units * a.selling_price_per_unit,
        2
    ) AS revenue,

    ROUND(
        k.delivered_units * a.standard_cost_per_unit,
        2
    ) AS standard_cogs,

    ROUND(
        k.delivered_units * (
            a.selling_price_per_unit
            - a.standard_cost_per_unit
        ),
        2
    ) AS standard_gross_profit,

    ROUND(
        100.0 * (
            a.selling_price_per_unit
            - a.standard_cost_per_unit
        ) / NULLIF(a.selling_price_per_unit, 0)
          * CASE WHEN k.delivered_units > 0
                 THEN 1 ELSE NULL END,
        2
    ) AS standard_gross_margin_pct

FROM analytics.scenario_kpis AS k

CROSS JOIN unit_costs AS a;