import json
import hashlib
import math

from pathlib import Path

import duckdb
import yaml

from src.simulation.work_calendar import (
    resource_work_intervals,
    business_work_intervals
)


def scheduled_overtime_hours(config, resource):

    resource_intervals = resource_work_intervals(
        config, resource
    )

    regular_intervals = business_work_intervals(config)

    total_minutes = sum(
        end - start
        for start, end in resource_intervals
    )

    regular_minutes = sum(
        end - start
        for start, end in regular_intervals
    )

    return (total_minutes - regular_minutes) / 60


def calculate_overtime_costs(config, assumptions):

    line_rate = assumptions[
        "production_line_premium_per_hour"
    ]

    forklift_rate = assumptions[
        "forklift_premium_per_hour"
    ]

    for rate in [line_rate, forklift_rate]:

        if (
            not isinstance(rate, (int, float))
            or isinstance(rate, bool)
            or not math.isfinite(rate)
            or rate < 0
        ):
            raise ValueError("Invalid overtime rate")

    line_hours = sum(
        scheduled_overtime_hours(config, line)
        for line in config["production"]["lines"]
    )

    transport = config.get("transport")

    forklift_hours = 0

    if transport is not None:

        forklift_hours = (
            scheduled_overtime_hours(config, transport)
            * transport["number_of_forklifts"]
        )

    production_cost = line_hours * line_rate

    transport_cost = forklift_hours * forklift_rate

    return {
        "line_overtime_hours": line_hours,
        "forklift_overtime_hours": forklift_hours,
        "production_overtime_cost": production_cost,
        "transport_overtime_cost": transport_cost,
        "total_overtime_cost": production_cost + transport_cost
    }


def save_overtime_costs(connection, assumptions):

    connection.execute(
        """
        CREATE SCHEMA IF NOT EXISTS analytics;

        CREATE TABLE IF NOT EXISTS analytics.overtime_assumptions (
            assumption_id VARCHAR PRIMARY KEY,
            currency VARCHAR NOT NULL,
            line_hourly_premium DOUBLE NOT NULL,
            forklift_hourly_premium DOUBLE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS analytics.overtime_costs (
            run_id VARCHAR NOT NULL,
            assumption_id VARCHAR NOT NULL,
            line_overtime_hours DOUBLE NOT NULL,
            forklift_overtime_hours DOUBLE NOT NULL,
            production_overtime_cost DOUBLE NOT NULL,
            transport_overtime_cost DOUBLE NOT NULL,
            total_overtime_cost DOUBLE NOT NULL,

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
        INSERT INTO analytics.overtime_assumptions
        VALUES (?, ?, ?, ?)
        ON CONFLICT DO NOTHING
        """,
        [
            assumption_id,
            assumptions["currency"],
            assumptions["production_line_premium_per_hour"],
            assumptions["forklift_premium_per_hour"]
        ]
    )

    runs = connection.execute(
        """
        SELECT run_id, config_json
        FROM raw.simulation_runs
        """
    ).fetchall()

    for run_id, config_json in runs:

        config = json.loads(config_json)

        costs = calculate_overtime_costs(
            config,
            assumptions
        )

        connection.execute(
            """
            INSERT INTO analytics.overtime_costs
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT DO NOTHING
            """,
            [
                run_id,
                assumption_id,
                costs["line_overtime_hours"],
                costs["forklift_overtime_hours"],
                costs["production_overtime_cost"],
                costs["transport_overtime_cost"],
                costs["total_overtime_cost"]
            ]
        )

    return assumption_id


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    with open(
        project_root / "config" / "overtime_costs.yaml",
        encoding="utf-8"
    ) as file:

        assumptions = yaml.safe_load(file)

    database_path = (
        project_root
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    with duckdb.connect(str(database_path)) as connection:

        assumption_id = save_overtime_costs(
            connection,
            assumptions
        )

        result = connection.execute(
            """
            SELECT
                r.scenario_id,
                o.line_overtime_hours,
                o.forklift_overtime_hours,
                o.production_overtime_cost,
                o.transport_overtime_cost,
                o.total_overtime_cost

            FROM analytics.overtime_costs AS o

            JOIN raw.simulation_runs AS r
                ON o.run_id = r.run_id

            WHERE o.assumption_id = ?

            ORDER BY r.scenario_id
            """,
            [assumption_id]
        ).df()

        print(result.to_string(index=False))