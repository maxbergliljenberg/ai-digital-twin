import json
import hashlib

from pathlib import Path

import duckdb
import yaml

from src.analytics.overtime import save_overtime_costs


def calculate_activity_costs(
    line_activity,
    received_material,
    completed_transports,
    assumptions
):

    estimated_material_consumption = 0
    conversion_cost = 0

    for line_id, position, material_per_unit, units in line_activity:

        line_rate = assumptions["conversion_cost_by_line"].get(
            line_id,
            assumptions["default_conversion_cost_per_unit"]
        )

        conversion_cost += units * line_rate

        if position == 1:

            estimated_material_consumption += (
                units * material_per_unit
            )

    material_rate = assumptions[
        "material_cost_per_raw_unit"
    ]

    material_cost = (
        estimated_material_consumption * material_rate
    )

    material_purchase_value = (
        received_material * material_rate
    )

    transport_cost = (
        completed_transports
        * assumptions["transport_cost_per_completed_trip"]
    )

    return {
        "estimated_material_consumption": estimated_material_consumption,
        "estimated_material_cost": material_cost,
        "conversion_cost": conversion_cost,
        "transport_cost": transport_cost,
        "material_purchase_value": material_purchase_value,
        "base_activity_cost": (
            material_cost + conversion_cost + transport_cost
        )
    }


def save_activity_costs(connection, assumptions):

    connection.execute(
        """
        CREATE SCHEMA IF NOT EXISTS analytics;

        CREATE TABLE IF NOT EXISTS analytics.activity_assumptions (
            assumption_id VARCHAR PRIMARY KEY,
            config_json JSON NOT NULL
        );

        CREATE TABLE IF NOT EXISTS analytics.activity_costs (
            run_id VARCHAR NOT NULL,
            assumption_id VARCHAR NOT NULL,
            estimated_material_consumption DOUBLE NOT NULL,
            estimated_material_cost DOUBLE NOT NULL,
            conversion_cost DOUBLE NOT NULL,
            transport_cost DOUBLE NOT NULL,
            material_purchase_value DOUBLE NOT NULL,
            base_activity_cost DOUBLE NOT NULL,

            PRIMARY KEY (run_id, assumption_id)
        );
        """
    )

    assumption_id = hashlib.sha256(
        json.dumps(
            assumptions,
            sort_keys=True
        ).encode("utf-8")
    ).hexdigest()

    connection.execute(
        """
        INSERT INTO analytics.activity_assumptions
        VALUES (?, ?)
        ON CONFLICT DO NOTHING
        """,
        [
            assumption_id,
            json.dumps(assumptions)
        ]
    )

    runs = connection.execute(
        """
        SELECT
            run_id,
            received_material,
            completed_transports
        FROM analytics.scenario_kpis
        """
    ).fetchall()

    for run_id, received_material, completed_transports in runs:

        line_activity = connection.execute(
            """
            SELECT
                l.line_id,
                l.line_position,
                l.material_per_unit,

                COALESCE(
                    SUM(f.quantity) FILTER (
                        WHERE f.event_type = 'production_completed'
                    ), 0
                ) AS completed_units

            FROM warehouse.dim_line AS l

            LEFT JOIN warehouse.fact_production_events AS f
                ON l.line_key = f.line_key

            WHERE l.run_id = ?

            GROUP BY
                l.line_id,
                l.line_position,
                l.material_per_unit
            """,
            [run_id]
        ).fetchall()

        costs = calculate_activity_costs(
            line_activity,
            received_material,
            completed_transports,
            assumptions
        )

        connection.execute(
            """
            INSERT INTO analytics.activity_costs
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT DO NOTHING
            """,
            [
                run_id,
                assumption_id,
                costs["estimated_material_consumption"],
                costs["estimated_material_cost"],
                costs["conversion_cost"],
                costs["transport_cost"],
                costs["material_purchase_value"],
                costs["base_activity_cost"]
            ]
        )

    return assumption_id


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    with open(
        project_root / "config" / "activity_costs.yaml",
        encoding="utf-8"
    ) as file:

        assumptions = yaml.safe_load(file)

    with open(
        project_root / "config" / "overtime_costs.yaml",
        encoding="utf-8"
    ) as file:

        overtime_assumptions = yaml.safe_load(file)

    if assumptions["currency"] != overtime_assumptions["currency"]:
        raise ValueError("Currency mismatch")

    database_path = (
        project_root
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    with duckdb.connect(str(database_path)) as connection:

        activity_id = save_activity_costs(
            connection,
            assumptions
        )

        overtime_id = save_overtime_costs(
            connection,
            overtime_assumptions
        )

        result = connection.execute(
            """
            SELECT
                k.scenario_id,
                k.produced_units,

                a.estimated_material_cost,
                a.conversion_cost,
                a.transport_cost,

                o.total_overtime_cost,

                a.base_activity_cost
                    + o.total_overtime_cost
                    AS total_estimated_cost,

                ROUND(
                    (a.base_activity_cost + o.total_overtime_cost)
                    / NULLIF(k.produced_units, 0),
                    2
                ) AS activity_cost_per_final_unit

            FROM analytics.scenario_kpis AS k

            JOIN analytics.activity_costs AS a
                ON k.run_id = a.run_id

            JOIN analytics.overtime_costs AS o
                ON k.run_id = o.run_id

            WHERE a.assumption_id = ?
              AND o.assumption_id = ?

            ORDER BY k.scenario_id
            """,
            [activity_id, overtime_id]
        ).df()

        print(result.to_string(index=False))