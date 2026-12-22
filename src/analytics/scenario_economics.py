from src.analytics.activity_costs import calculate_activity_costs
from src.analytics.overtime import calculate_overtime_costs


def evaluate_scenario_economics(
    scenario_result,
    financial_assumptions,
    activity_assumptions,
    overtime_assumptions
):

    currencies = {
        financial_assumptions["currency"],
        activity_assumptions["currency"],
        overtime_assumptions["currency"]
    }

    if len(currencies) != 1:
        raise ValueError("Currency mismatch")

    config = scenario_result["config"]

    events = scenario_result["events"]

    metrics = scenario_result["metrics"]

    line_activity = []

    for position, line in enumerate(
        config["production"]["lines"],
        start=1
    ):

        completed_units = sum(
            event["quantity"]
            for event in events
            if event["event_type"] == "production_completed"
            and event["line_id"] == line["line_id"]
        )

        line_activity.append((
            line["line_id"],
            position,
            line["material_per_unit"],
            completed_units
        ))

    received_material = sum(
        event["quantity"]
        for event in events
        if event["event_type"] == "material_delivery"
    )

    completed_transports = sum(
        1 for event in events
        if event["event_type"] == "transport_completed"
    )

    activity = calculate_activity_costs(
        line_activity,
        received_material,
        completed_transports,
        activity_assumptions
    )

    overtime = calculate_overtime_costs(
        config,
        overtime_assumptions
    )

    selling_price = financial_assumptions[
        "selling_price_per_unit"
    ]

    standard_unit_cost = (
        financial_assumptions["standard_material_cost_per_unit"]
        + financial_assumptions["standard_production_cost_per_unit"]
        + financial_assumptions["standard_logistics_cost_per_unit"]
    )

    delivered = metrics["delivered_units"]

    produced = metrics["produced_units"]

    revenue = delivered * selling_price

    standard_cogs = delivered * standard_unit_cost

    total_activity_cost = (
        activity["base_activity_cost"]
        + overtime["total_overtime_cost"]
    )

    finished_goods = (
        config["inventory"].get("initial_finished_goods", 0)
        + produced
        - delivered
    )

    return {
        "Revenue": revenue,
        "Standard COGS": standard_cogs,
        "Standard gross profit": revenue - standard_cogs,
        "Estimated material cost": activity["estimated_material_cost"],
        "Conversion cost": activity["conversion_cost"],
        "Transport cost": activity["transport_cost"],
        "Overtime premium": overtime["total_overtime_cost"],
        "Total estimated activity cost": total_activity_cost,

        "Activity cost per final unit": (
            total_activity_cost / produced
            if produced > 0 else None
        ),

        "Closing finished goods value": (
            finished_goods * standard_unit_cost
        )
    }