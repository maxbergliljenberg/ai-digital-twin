import json

from copy import deepcopy
from pathlib import Path

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.experiments.factory_experiments import (
    BASELINE_PARAMETERS,
    build_experiment_config,
    config_fingerprint
)

from src.pipeline.export_factory_run import (
    write_json
)


def identify_disruption_candidates(config):

    candidates = []

    disruptions = config.get(
        "disruptions",
        {}
    )

    for stop in disruptions.get(
        "line_stops",
        []
    ):

        candidates.append({

            "candidate_id":

                f"line:{stop['disruption_id']}",

            "resource_type": "line",

            "resource_id": stop["line_id"],

            "disruption_id":
                stop["disruption_id"],

            "start_minutes":
                stop["start_minutes"],

            "duration_minutes":
                stop["duration_minutes"]
        })

    for stop in disruptions.get(
        "truck_stops",
        []
    ):

        candidates.append({

            "candidate_id":

                f"truck:{stop['disruption_id']}",

            "resource_type": "truck",

            "resource_id": stop["truck_id"],

            "disruption_id":
                stop["disruption_id"],

            "start_minutes":
                stop["start_minutes"],

            "duration_minutes":
                stop["duration_minutes"]
        })

    for supplier in config.get(
        "suppliers",
        []
    ):

        supplier_id = supplier["supplier_id"]

        for delivery_number in supplier.get(
            "cancelled_deliveries",
            []
        ):

            candidates.append({

                "candidate_id":

                    f"supplier:{supplier_id}:"
                    f"{delivery_number}",

                "resource_type": "supplier",

                "resource_id": supplier_id,

                "delivery_number": delivery_number
            })

    return candidates


def remove_disruptions(
    config,
    candidates
):

    modified = deepcopy(config)

    disruptions = modified.get(
        "disruptions",
        {}
    )

    line_ids = {

        candidate["disruption_id"]

        for candidate in candidates

        if candidate["resource_type"] == "line"
    }

    truck_ids = {

        candidate["disruption_id"]

        for candidate in candidates

        if candidate["resource_type"] == "truck"
    }

    disruptions["line_stops"] = [

        stop

        for stop in disruptions.get(
            "line_stops",
            []
        )

        if stop["disruption_id"] not in line_ids
    ]

    disruptions["truck_stops"] = [

        stop

        for stop in disruptions.get(
            "truck_stops",
            []
        )

        if stop["disruption_id"] not in truck_ids
    ]

    modified["disruptions"] = disruptions

    cancelled_deliveries = {

        (
            candidate["resource_id"],

            candidate["delivery_number"]
        )

        for candidate in candidates

        if candidate["resource_type"] == "supplier"
    }

    for supplier in modified.get(
        "suppliers",
        []
    ):

        supplier["cancelled_deliveries"] = [

            delivery

            for delivery in supplier.get(
                "cancelled_deliveries",
                []
            )

            if (

                supplier["supplier_id"],

                delivery

            ) not in cancelled_deliveries
        ]

    return modified


def summarize_outcome(result):

    metrics = result["metrics"]

    return {

        "finished_products":
            metrics["finished_products"],

        "delivered_units":
            metrics["delivered_units"],

        "unfulfilled_units":
            metrics["unfulfilled_units"],

        "fill_rate_pct":
            metrics["fill_rate_pct"],

        "material_shortage_events":
            metrics["material_shortage_events"],

        "output_blocked_events":
            metrics["output_blocked_events"],

        "completed_transports":
            metrics["completed_transports"]
    }


def calculate_recovery(
    observed,
    counterfactual
):

    observed_fill = observed["fill_rate_pct"]

    alternative_fill = counterfactual[
        "fill_rate_pct"
    ]

    return {

        "production_recovery":

            counterfactual["finished_products"]

            - observed["finished_products"],

        "delivery_recovery":

            counterfactual["delivered_units"]

            - observed["delivered_units"],

        "unfulfilled_units_reduction":

            observed["unfulfilled_units"]

            - counterfactual["unfulfilled_units"],

        "fill_rate_change_pp":

            alternative_fill - observed_fill

            if observed_fill is not None

            and alternative_fill is not None

            else None
    }


def analyze_factory_root_causes(
    config,
    duration_minutes=None,
    max_candidates=20
):

    if duration_minutes is None:

        duration_minutes = (

            config["simulation"]["operating_days"]

            * config["simulation"]["minutes_per_day"]
        )

    candidates = identify_disruption_candidates(
        config
    )

    if len(candidates) > max_candidates:

        raise ValueError(
            "Too many root cause candidates"
        )

    observed = summarize_outcome(

        run_factory(

            config,

            duration_minutes=duration_minutes
        )
    )

    evaluated_candidates = []

    for candidate in candidates:

        counterfactual_config = remove_disruptions(

            config,

            [candidate]
        )

        counterfactual = summarize_outcome(

            run_factory(

                counterfactual_config,

                duration_minutes=duration_minutes
            )
        )

        recovery = calculate_recovery(

            observed,

            counterfactual
        )

        evaluated_candidates.append({

            **candidate,

            "counterfactual_outcome":
                counterfactual,

            **recovery
        })

    ranked = sorted(

        evaluated_candidates,

        key=lambda item: (

            -item["production_recovery"],

            -item["delivery_recovery"],

            item["candidate_id"]
        )
    )

    if not candidates:

        without_all = observed.copy()

    elif len(candidates) == 1:

        without_all = evaluated_candidates[0][
            "counterfactual_outcome"
        ]

    else:

        without_all = summarize_outcome(

            run_factory(

                remove_disruptions(
                    config,
                    candidates
                ),

                duration_minutes=duration_minutes
            )
        )

    joint_recovery = calculate_recovery(

        observed,

        without_all
    )

    individual_sum = sum(

        candidate["production_recovery"]

        for candidate in ranked
    )

    return {

        "status": "success",

        "method": "counterfactual_disruption_removal",

        "config_hash":
            config_fingerprint(config),

        "duration_minutes": duration_minutes,

        "candidates_evaluated":
            len(candidates),

        "observed_outcome":
            observed,

        "without_all_disruptions":
            without_all,

        "joint_recovery":
            joint_recovery,

        "ranked_candidates":
            ranked,

        "sum_individual_production_recovery":
            individual_sum,

        "joint_minus_individual_recovery":

            joint_recovery["production_recovery"]

            - individual_sum
    }


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    base_config = load_factory_config(

        project_root / "config" / "factory.yaml"
    )

    parameters = {

        **BASELINE_PARAMETERS,

        "line_stop_minutes": 480
    }

    config = build_experiment_config(

        base_config,

        parameters
    )

    report = analyze_factory_root_causes(
        config
    )

    report_path = (

        project_root

        / "data"

        / "factory"

        / "diagnostics"

        / "root_cause_demo.json"
    )

    report_path.parent.mkdir(

        parents=True,

        exist_ok=True
    )

    write_json(

        report_path,

        report
    )

    print(

        json.dumps(

            report,

            indent=2
        )
    )

    print(f"\nRCA report: {report_path}")