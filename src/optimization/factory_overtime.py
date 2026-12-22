from pathlib import Path
from copy import deepcopy

import pandas as pd

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.simulation.factory_validation import (
    require,
    positive_integer,
    non_negative_number,
    valid_id
)

from src.simulation.factory_scenarios import (
    build_factory_scenarios,
    apply_overtime,
    simulation_duration,
    scheduled_overtime_hours,
    weekend_finished_units
)

from src.analytics.factory_economics import (
    load_economic_assumptions,
    validate_economics,
    calculate_factory_economics
)


def clear_overtime(config):

    scenario = deepcopy(config)

    scenario.setdefault("calendar", {}).update({
        "saturday_hours": 0,
        "sunday_hours": 0
    })

    for line in scenario["production_lines"]:

        line.pop("overtime", None)

    for truck in scenario["trucks"]:

        truck.pop("overtime", None)

    return scenario


def build_overtime_strategies(config, affected_line):

    line_ids = [
        line["line_id"]
        for line in config["production_lines"]
    ]

    assembly_ids = [
        line["line_id"]
        for line in config["production_lines"]
        if line["role"] == "assembly"
    ]

    truck_ids = [
        truck["truck_id"]
        for truck in config["trucks"]
    ]

    require(
        affected_line in line_ids,
        "Unknown affected production line"
    )

    require(
        bool(assembly_ids),
        "No assembly lines configured"
    )

    targeted_lines = list(
        dict.fromkeys(
            [affected_line] + assembly_ids
        )
    )

    return [

        {
            "strategy_id": "assembly_and_trucks",
            "line_ids": assembly_ids,
            "truck_ids": truck_ids
        },

        {
            "strategy_id": "targeted_overtime",
            "line_ids": targeted_lines,
            "truck_ids": truck_ids
        },

        {
            "strategy_id": "full_overtime",
            "line_ids": line_ids,
            "truck_ids": truck_ids
        }
    ]


def candidate_is_feasible(
    finished_products,
    production_target,
    fill_rate_pct,
    minimum_fill_rate_pct=None
):

    if finished_products < production_target:

        return False

    if minimum_fill_rate_pct is not None:

        if fill_rate_pct is None:

            return False

        if fill_rate_pct < minimum_fill_rate_pct:

            return False

    return True


def evaluate_candidate(
    config,
    assumptions,
    strategy_id,
    saturday_hours,
    production_target,
    minimum_fill_rate_pct
):

    result = run_factory(
        config,
        duration_minutes=simulation_duration(config)
    )

    metrics = result["metrics"]

    economics = calculate_factory_economics(
        config,
        result,
        assumptions
    )

    overtime = scheduled_overtime_hours(config)

    produced = metrics["finished_products"]

    fill_rate = metrics["fill_rate_pct"]

    return {

        "strategy_id": strategy_id,

        "saturday_hours": saturday_hours,

        "finished_products": produced,

        "weekend_production": weekend_finished_units(
            result["events"],
            config["simulation"]["minutes_per_day"]
        ),

        "production_gap": max(
            0,
            production_target - produced
        ),

        "production_surplus": max(
            0,
            produced - production_target
        ),

        "delivered_units": metrics["delivered_units"],

        "fill_rate_pct": fill_rate,

        "line_overtime_hours": overtime[
            "line_overtime_hours"
        ],

        "truck_overtime_hours": overtime[
            "truck_overtime_hours"
        ],

        "total_overtime_cost": economics[
            "total_overtime_cost"
        ],

        "total_activity_cost": economics[
            "total_activity_cost"
        ],

        "feasible": candidate_is_feasible(
            produced,
            production_target,
            fill_rate,
            minimum_fill_rate_pct
        )
    }


def select_best_candidate(candidates):

    feasible = [
        candidate
        for candidate in candidates
        if candidate["feasible"]
    ]

    if not feasible:

        return None

    return min(
        feasible,
        key=lambda candidate: (
            candidate["total_activity_cost"],
            candidate["total_overtime_cost"],
            candidate["production_surplus"],
            candidate["saturday_hours"],
            candidate["strategy_id"]
        )
    )


def optimize_overtime(
    config,
    assumptions,
    production_target,
    strategies,
    hours_candidates,
    minimum_fill_rate_pct=None
):

    require(
        positive_integer(production_target),
        "Invalid production target"
    )

    require(
        bool(hours_candidates),
        "Missing overtime candidates"
    )

    for hours in hours_candidates:

        require(
            non_negative_number(hours)
            and hours <= 24,
            "Invalid candidate hours"
        )

    if minimum_fill_rate_pct is not None:

        require(
            non_negative_number(
                minimum_fill_rate_pct
            )
            and minimum_fill_rate_pct <= 100,
            "Invalid minimum fill rate"
        )

    base = clear_overtime(config)

    validate_economics(base, assumptions)

    strategy_ids = set()

    for strategy in strategies:

        strategy_id = strategy["strategy_id"]

        require(
            valid_id(strategy_id)
            and strategy_id != "no_overtime"
            and strategy_id not in strategy_ids,
            "Invalid strategy ID"
        )

        strategy_ids.add(strategy_id)

        apply_overtime(
            base,
            strategy["line_ids"],
            strategy["truck_ids"],
            saturday_hours=0
        )

    positive_hours = sorted({
        hours
        for hours in hours_candidates
        if hours > 0
    })

    require(
        1 + len(strategies) * len(positive_hours) <= 100,
        "Too many simulation candidates"
    )

    baseline = evaluate_candidate(
        base,
        assumptions,
        strategy_id="no_overtime",
        saturday_hours=0,
        production_target=production_target,
        minimum_fill_rate_pct=minimum_fill_rate_pct
    )

    candidates = [baseline]

    baseline_cost = baseline["total_activity_cost"]

    for strategy in strategies:

        for hours in positive_hours:

            scenario = apply_overtime(
                base,
                line_ids=strategy["line_ids"],
                truck_ids=strategy["truck_ids"],
                saturday_hours=hours
            )

            candidate = evaluate_candidate(
                scenario,
                assumptions,
                strategy_id=strategy["strategy_id"],
                saturday_hours=hours,
                production_target=production_target,
                minimum_fill_rate_pct=minimum_fill_rate_pct
            )

            candidates.append(candidate)

    for candidate in candidates:

        candidate["incremental_activity_cost"] = round(

            candidate["total_activity_cost"]
            - baseline_cost,

            2
        )

    best = select_best_candidate(candidates)

    best_config = None

    if best is not None:

        if best["strategy_id"] == "no_overtime":

            best_config = deepcopy(base)

        else:

            strategy = next(

                strategy for strategy in strategies

                if strategy["strategy_id"]
                == best["strategy_id"]
            )

            best_config = apply_overtime(
                base,
                line_ids=strategy["line_ids"],
                truck_ids=strategy["truck_ids"],
                saturday_hours=best["saturday_hours"]
            )

    return {

        "comparison": pd.DataFrame(candidates),

        "best_candidate": best,

        "best_config": best_config
    }


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    config = load_factory_config(
        project_root / "config" / "factory.yaml"
    )

    assumptions = load_economic_assumptions(
        project_root / "config" / "factory_economics.yaml"
    )

    scenarios = build_factory_scenarios(config)

    disruption = scenarios["disruption"]

    strategies = build_overtime_strategies(
        disruption,
        affected_line="LINE_02"
    )

    print("Evaluating overtime strategies...")

    result = optimize_overtime(
        disruption,
        assumptions,
        production_target=1800,
        strategies=strategies,
        hours_candidates=list(range(9))
    )

    comparison = result["comparison"]

    print("\nOvertime comparison:")

    print(
        comparison[
            [
                "strategy_id",
                "saturday_hours",
                "finished_products",
                "production_gap",
                "production_surplus",
                "total_overtime_cost",
                "incremental_activity_cost",
                "feasible"
            ]
        ].to_string(index=False)
    )

    print("\nBest feasible alternative:")

    best = result["best_candidate"]

    if best is None:

        print("No feasible alternative found")

    else:

        for key, value in best.items():

            print(f"{key}: {value}")