import json
import math

from pathlib import Path

import duckdb

from src.simulation.work_calendar import resource_work_intervals


def calculate_line_capacity(config, line, completed_units):

    intervals = resource_work_intervals(config, line)

    cycle_time = line["cycle_time_minutes"]

    if cycle_time <= 0:
        raise ValueError("Invalid cycle time")

    scheduled_minutes = sum(
        end - start
        for start, end in intervals
    )

    theoretical_capacity = sum(
        math.floor((end - start) / cycle_time)
        for start, end in intervals
    )

    utilization = (
        completed_units / theoretical_capacity * 100
        if theoretical_capacity > 0 else None
    )

    return {
        "scheduled_hours": scheduled_minutes / 60,
        "theoretical_capacity": theoretical_capacity,
        "completed_units": completed_units,
        "unused_capacity": (
            theoretical_capacity - completed_units
        ),
        "capacity_utilization_pct": utilization
    }


def save_capacity_kpis(connection):

    connection.execute(
        """
        CREATE SCHEMA IF NOT EXISTS analytics;

        CREATE TABLE IF NOT EXISTS analytics.line_capacity (
            run_id VARCHAR NOT NULL,
            line_id VARCHAR NOT NULL,
            scheduled_hours DOUBLE NOT NULL,
            theoretical_capacity INTEGER NOT NULL,
            completed_units DOUBLE NOT NULL,
            unused_capacity DOUBLE NOT NULL,
            capacity_utilization_pct DOUBLE,

            PRIMARY KEY (run_id, line_id)
        );
        """
    )

    runs = connection.execute(
        """
        SELECT run_id, config_json
        FROM raw.simulation_runs
        """
    ).fetchall()

    for run_id, config_json in runs:

        config = json.loads(config_json)

        for line in config["production"]["lines"]:

            line_id = line["line_id"]

            line_key = f"{run_id}|{line_id}"

            completed_units = connection.execute(
                """
                SELECT COALESCE(SUM(quantity), 0)

                FROM warehouse.fact_production_events

                WHERE line_key = ?
                  AND event_type = 'production_completed'
                """,
                [line_key]
            ).fetchone()[0]

            result = calculate_line_capacity(
                config,
                line,
                completed_units
            )

            connection.execute(
                """
                INSERT INTO analytics.line_capacity
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                [
                    run_id,
                    line_id,
                    result["scheduled_hours"],
                    result["theoretical_capacity"],
                    result["completed_units"],
                    result["unused_capacity"],
                    result["capacity_utilization_pct"]
                ]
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

        save_capacity_kpis(connection)

        result = connection.execute(
            """
            SELECT
                r.scenario_id,
                c.line_id,
                c.scheduled_hours,
                c.theoretical_capacity,
                c.completed_units,
                c.unused_capacity,

                ROUND(
                    c.capacity_utilization_pct, 2
                ) AS capacity_utilization_pct

            FROM analytics.line_capacity AS c

            JOIN raw.simulation_runs AS r
                ON c.run_id = r.run_id

            ORDER BY r.scenario_id, c.line_id
            """
        ).df()

        print(result.to_string(index=False))