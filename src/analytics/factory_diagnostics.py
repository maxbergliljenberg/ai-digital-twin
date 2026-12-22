import argparse
import json

from pathlib import Path

import duckdb
import pandas as pd

from src.pipeline.export_factory_run import (
    write_json
)


def native_number(value):

    if pd.isna(value):

        return None

    return float(value)


def read_diagnostic_data(connection, run_id):

    kpis = connection.execute(

        """
        SELECT *

        FROM factory_analytics.scenario_kpis

        WHERE run_id = ?
        """,

        [run_id]

    ).df()

    if kpis.empty:

        raise ValueError(
            f"Simulation not found: {run_id}"
        )

    daily = connection.execute(

        """
        SELECT
            simulation_day,
            line_id,
            role,
            produced_units,
            finished_products,
            material_shortage_events,
            output_blocked_events

        FROM factory_analytics.daily_line_production

        WHERE run_id = ?
        """,

        [run_id]

    ).df()

    trucks = connection.execute(

        """
        SELECT
            truck_id,
            completed_jobs,
            cross_area_jobs,
            avg_queue_wait_minutes

        FROM factory_analytics.truck_performance

        WHERE run_id = ?
        """,

        [run_id]

    ).df()

    suppliers = connection.execute(

        """
        SELECT
            supplier_id,
            material_id,

            SUM(
                scheduled_quantity
                - received_quantity
            ) AS missing_units

        FROM factory_warehouse.fact_supplier_deliveries

        WHERE run_id = ?

        GROUP BY
            supplier_id,
            material_id
        """,

        [run_id]

    ).df()

    disruptions = connection.execute(

        """
        SELECT
            resource_type,
            resource_id,
            time_minutes,
            configured_duration_minutes

        FROM factory_warehouse.fact_disruption_events

        WHERE run_id = ?

          AND event_type = 'disruption_started'
        """,

        [run_id]

    ).df()

    return {

        "kpis": kpis.iloc[0].to_dict(),

        "daily": daily,

        "trucks": trucks,

        "suppliers": suppliers,

        "disruptions": disruptions
    }


def create_signal(
    signal_type,
    resource_id,
    priority,
    description,
    reference_value=None,
    alternative_value=None
):

    reference_value = native_number(
        reference_value
    )

    alternative_value = native_number(
        alternative_value
    )

    return {

        "signal_type": signal_type,

        "resource_id": resource_id,

        "priority": priority,

        "description": description,

        "reference_value": reference_value,

        "alternative_value": alternative_value,

        "difference": (

            alternative_value - reference_value

            if reference_value is not None

            and alternative_value is not None

            else None
        )
    }


def compare_kpis(reference, alternative):

    selected_metrics = [

        "finished_products",

        "delivered_units",

        "unfulfilled_units",

        "fill_rate_pct",

        "completed_transports",

        "material_shortage_events",

        "output_blocked_events"
    ]

    comparison = []

    for metric in selected_metrics:

        reference_value = native_number(
            reference["kpis"][metric]
        )

        alternative_value = native_number(
            alternative["kpis"][metric]
        )

        comparison.append({

            "metric": metric,

            "reference": reference_value,

            "alternative": alternative_value,

            "difference": (

                alternative_value - reference_value

                if reference_value is not None

                and alternative_value is not None

                else None
            )
        })

    return comparison


def compare_lines(reference, alternative):

    columns = [

        "produced_units",

        "material_shortage_events",

        "output_blocked_events"
    ]

    reference_lines = (

        reference["daily"]

        .groupby(
            ["line_id", "role"],
            as_index=False
        )[columns]

        .sum()
    )

    alternative_lines = (

        alternative["daily"]

        .groupby(
            ["line_id", "role"],
            as_index=False
        )[columns]

        .sum()
    )

    return reference_lines.merge(

        alternative_lines,

        on=["line_id", "role"],

        suffixes=[
            "_reference",
            "_alternative"
        ],

        validate="one_to_one"
    )


def first_production_loss_day(
    reference,
    alternative
):

    reference_daily = (

        reference["daily"]

        .groupby("simulation_day")[
            "finished_products"
        ]

        .sum()
    )

    alternative_daily = (

        alternative["daily"]

        .groupby("simulation_day")[
            "finished_products"
        ]

        .sum()
    )

    difference = (

        alternative_daily

        - reference_daily
    )

    losses = difference[
        difference < 0
    ]

    if losses.empty:

        return None

    return int(
        losses.index.min()
    )


def validate_comparability(
    reference,
    alternative
):

    if reference["kpis"]["duration_minutes"] != (

        alternative["kpis"]["duration_minutes"]

    ):

        raise ValueError(
            "Simulation durations must match"
        )

    reference_lines = set(

        reference["daily"][

            ["line_id", "role", "simulation_day"]

        ].itertuples(
            index=False,
            name=None
        )
    )

    alternative_lines = set(

        alternative["daily"][

            ["line_id", "role", "simulation_day"]

        ].itertuples(
            index=False,
            name=None
        )
    )

    if reference_lines != alternative_lines:

        raise ValueError(
            "Production line structures must match"
        )

    if set(reference["trucks"]["truck_id"]) != (

        set(alternative["trucks"]["truck_id"])

    ):

        raise ValueError(
            "Truck structures must match"
        )


def analyze_deviations(
    reference,
    alternative,
    wait_threshold_minutes=1.0
):

    validate_comparability(

        reference,

        alternative
    )

    signals = []

    for row in alternative[
        "disruptions"
    ].itertuples(index=False):

        signals.append(

            create_signal(

                "recorded_disruption",

                row.resource_id,

                1,

                f"Recorded {row.resource_type} disruption "
                f"at simulation minute "
                f"{row.time_minutes}."
            )
        )

    suppliers = reference["suppliers"].merge(

        alternative["suppliers"],

        on=["supplier_id", "material_id"],

        how="outer",

        suffixes=[
            "_reference",
            "_alternative"
        ]
    ).fillna(0)

    for row in suppliers.itertuples(
        index=False
    ):

        if row.missing_units_alternative > (
            row.missing_units_reference
        ):

            signals.append(

                create_signal(

                    "supplier_shortfall",

                    row.supplier_id,

                    2,

                    f"Increased supplier shortfall "
                    f"for material {row.material_id}.",

                    row.missing_units_reference,

                    row.missing_units_alternative
                )
            )

    lines = compare_lines(

        reference,

        alternative
    )

    for row in lines.itertuples(
        index=False
    ):

        if (

            row.role == "component"

            and row.produced_units_alternative
            < row.produced_units_reference

        ):

            signals.append(

                create_signal(

                    "component_production_loss",

                    row.line_id,

                    3,

                    "Reduced component production.",

                    row.produced_units_reference,

                    row.produced_units_alternative
                )
            )

        if row.material_shortage_events_alternative > (

            row.material_shortage_events_reference

        ):

            signals.append(

                create_signal(

                    "increased_material_shortage",

                    row.line_id,

                    2,

                    "More material shortage events.",

                    row.material_shortage_events_reference,

                    row.material_shortage_events_alternative
                )
            )

        if row.output_blocked_events_alternative > (

            row.output_blocked_events_reference

        ):

            signals.append(

                create_signal(

                    "increased_output_blocking",

                    row.line_id,

                    3,

                    "More output blocking events.",

                    row.output_blocked_events_reference,

                    row.output_blocked_events_alternative
                )
            )

    trucks = reference["trucks"].merge(

        alternative["trucks"],

        on="truck_id",

        suffixes=[
            "_reference",
            "_alternative"
        ],

        validate="one_to_one"
    )

    for row in trucks.itertuples(
        index=False
    ):

        reference_wait = row.avg_queue_wait_minutes_reference

        alternative_wait = row.avg_queue_wait_minutes_alternative

        if pd.notna(reference_wait) and pd.notna(
            alternative_wait
        ):

            if (

                alternative_wait - reference_wait

                >= wait_threshold_minutes

            ):

                signals.append(

                    create_signal(

                        "increased_transport_wait",

                        row.truck_id,

                        3,

                        "Assigned jobs have longer average "
                        "queue waiting times.",

                        reference_wait,

                        alternative_wait
                    )
                )

    signals.sort(

        key=lambda item: (

            item["priority"],

            item["signal_type"],

            item["resource_id"]
        )
    )

    return {

        "status": "success",

        "reference_run_id":
            reference["kpis"]["run_id"],

        "alternative_run_id":
            alternative["kpis"]["run_id"],

        "first_production_loss_day":

            first_production_loss_day(

                reference,

                alternative
            ),

        "kpi_comparison":

            compare_kpis(

                reference,

                alternative
            ),

        "line_comparison":

            lines.to_dict(
                orient="records"
            ),

        "signals_found": len(signals),

        "signals": signals
    }


def diagnose_factory_runs(
    connection,
    reference_id,
    alternative_id
):

    if reference_id == alternative_id:

        raise ValueError(
            "Select two different simulation runs"
        )

    reference = read_diagnostic_data(

        connection,

        reference_id
    )

    alternative = read_diagnostic_data(

        connection,

        alternative_id
    )

    return analyze_deviations(

        reference,

        alternative
    )


def find_latest_scenario(
    connection,
    scenario_id
):

    result = connection.execute(

        """
        SELECT run_id

        FROM factory_warehouse.dim_run

        WHERE scenario_id = ?

        ORDER BY
            created_at_utc DESC,
            run_id DESC

        LIMIT 1
        """,

        [scenario_id]

    ).fetchone()

    if result is None:

        raise ValueError(

            f"Scenario not found: {scenario_id}. "

            "Save the simulation and update the warehouse."
        )

    return result[0]


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--reference",

        default="reference"
    )

    parser.add_argument(

        "--alternative",

        default="disruption_test"
    )

    arguments = parser.parse_args()

    project_root = Path(
        __file__
    ).resolve().parents[2]

    factory_root = (

        project_root / "data" / "factory"
    )

    database_path = (

        factory_root / "factory_twin.duckdb"
    )

    with duckdb.connect(

        str(database_path),

        read_only=True

    ) as connection:

        reference_id = find_latest_scenario(

            connection,

            arguments.reference
        )

        alternative_id = find_latest_scenario(

            connection,

            arguments.alternative
        )

        report = diagnose_factory_runs(

            connection,

            reference_id,

            alternative_id
        )

    report_path = (

        factory_root

        / "diagnostics"

        / "warehouse_diagnostics.json"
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

    print(f"\nDiagnostics report: {report_path}")