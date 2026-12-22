import json

from src.ui.factory_rca_data import (
    load_saved_factory_scenario
)

from src.optimization.factory_overtime import (
    build_overtime_strategies,
    optimize_overtime
)


def load_optimization_scenario(
    connection,
    run_id
):

    scenario = load_saved_factory_scenario(

        connection,

        run_id
    )

    row = connection.execute(
        """
        SELECT economics_json

        FROM factory_raw.runs

        WHERE run_id = ?
        """,
        [run_id]
    ).fetchone()

    economics = (

        json.loads(row[0])

        if row is not None
        and row[0] is not None

        else None
    )

    if not isinstance(economics, dict) or not economics:

        raise ValueError(

            "Saved economic assumptions are missing. "
            "Save the simulation with economic assumptions."
        )

    scenario["economics"] = economics

    return scenario


def optimize_saved_scenario(
    scenario,
    affected_line,
    production_target,
    max_saturday_hours,
    minimum_fill_rate_pct=None
):

    config = scenario["config"]

    assumptions = scenario["economics"]

    expected_duration = (

        config["simulation"]["operating_days"]

        * config["simulation"]["minutes_per_day"]
    )

    if scenario["duration_minutes"] != expected_duration:

        raise ValueError(
            "Optimization requires the complete simulation period"
        )

    if config["simulation"]["operating_days"] != 7:

        raise ValueError(
            "Overtime optimization currently requires a seven-day scenario"
        )

    line_ids = {

        line["line_id"]

        for line in config["production_lines"]
    }

    if affected_line not in line_ids:

        raise ValueError(
            "Unknown affected production line"
        )

    if (
        type(production_target) is not int
        or production_target <= 0
    ):

        raise ValueError(
            "Invalid production target"
        )

    if (
        type(max_saturday_hours) is not int
        or not 0 <= max_saturday_hours <= 24
    ):

        raise ValueError(
            "Invalid maximum overtime hours"
        )

    if minimum_fill_rate_pct is not None:

        if not 0 <= minimum_fill_rate_pct <= 100:

            raise ValueError(
                "Invalid minimum fill rate"
            )

    strategies = build_overtime_strategies(

        config,

        affected_line=affected_line
    )

    return optimize_overtime(

        config,

        assumptions,

        production_target=production_target,

        strategies=strategies,

        hours_candidates=list(
            range(max_saturday_hours + 1)
        ),

        minimum_fill_rate_pct=
            minimum_fill_rate_pct
    )