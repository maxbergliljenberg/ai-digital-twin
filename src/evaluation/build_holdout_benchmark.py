import json

from collections import Counter
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import duckdb

from src.simulation.factory_engine import run_factory

from src.simulation.factory_scenarios import apply_overtime

from src.ui.factory_optimization_data import (
    load_optimization_scenario,
    optimize_saved_scenario
)


def read_number(connection, sql, parameters):

    rows = connection.execute(
        sql,
        parameters
    ).fetchall()

    if len(rows) != 1 or rows[0][0] is None:

        raise ValueError(
            "Expected one non-null benchmark value"
        )

    value = rows[0][0]

    if isinstance(value, Decimal):

        return float(value)

    return value


def latest_run_id(connection, scenario_id):

    row = connection.execute(
        """
        SELECT run_id

        FROM factory_warehouse.dim_run

        WHERE scenario_id = ?

        ORDER BY created_at_utc DESC, run_id

        LIMIT 1
        """,
        [scenario_id]
    ).fetchone()

    if row is None:

        raise ValueError(
            f"Scenario not found: {scenario_id}"
        )

    return row[0]


def scenario_kpi(connection, run_id, metric):

    return read_number(
        connection,
        f"""
        SELECT {metric}

        FROM factory_analytics.scenario_kpis

        WHERE run_id = ?
        """,
        [run_id]
    )


def build_holdout(database_path):

    cases = []

    def add(category, question, expected, tool):

        cases.append({

            "case_id": f"HO_{len(cases) + 1:03d}",

            "category": category,

            "question": question,

            "expected": expected,

            "preferred_tools": [tool],

            "rubric": None
        })

    with duckdb.connect(
        str(database_path),
        read_only=True
    ) as connection:

        reference_id = latest_run_id(
            connection,
            "holdout_reference"
        )

        alternative_id = latest_run_id(
            connection,
            "holdout_disruption"
        )

        scenarios = [

            load_optimization_scenario(
                connection,
                reference_id
            ),

            load_optimization_scenario(
                connection,
                alternative_id
            )
        ]

        metrics = [

            ("finished_products", "antal färdiga produkter"),

            ("unfulfilled_units", "antal ej levererade enheter"),

            ("fill_rate_pct", "fyllnadsgrad i procent"),

            ("cross_area_transports", "antal transporter mellan områden")
        ]

        for index, scenario in enumerate(scenarios):

            run_id = scenario["run_id"]

            for metric, label in metrics:

                value = scenario_kpi(
                    connection,
                    run_id,
                    metric
                )

                add(
                    "scenario_kpis",
                    f"Ange {label} för hela körningen {run_id}.",
                    {metric: value},
                    "get_scenario_kpis"
                )

            day = 5 if index == 0 else 4

            value = read_number(
                connection,
                """
                SELECT SUM(finished_products)

                FROM factory_analytics.daily_line_production

                WHERE run_id = ?

                  AND simulation_day = ?
                """,
                [run_id, day]
            )

            add(
                "daily_production",
                f"Hur stor var slutproduktionen under "
                f"dag {day} i körningen {run_id}?",
                {"finished_products": value},
                "get_daily_production"
            )

            value = read_number(
                connection,
                """
                SELECT SUM(produced_units)

                FROM factory_analytics.daily_line_production

                WHERE run_id = ?

                  AND line_id = 'LINE_02'
                """,
                [run_id]
            )

            add(
                "production_lines",
                f"Hur många komponenter producerade LINE_02 "
                f"sammanlagt under körningen {run_id}?",
                {"produced_units": value},
                "get_daily_production"
            )

            value = read_number(
                connection,
                """
                SELECT SUM(output_blocked_events)

                FROM factory_analytics.daily_line_production

                WHERE run_id = ?

                  AND line_id = 'LINE_03'
                """,
                [run_id]
            )

            add(
                "production_lines",
                f"Hur många blockeringshändelser registrerades "
                f"för LINE_03 under hela körningen {run_id}?",
                {"output_blocked_events": value},
                "get_daily_production"
            )

            value = read_number(
                connection,
                """
                SELECT completed_jobs

                FROM factory_analytics.truck_performance

                WHERE run_id = ?

                  AND truck_id = 'TRUCK_03'
                """,
                [run_id]
            )

            add(
                "truck_performance",
                f"Hur många transportuppdrag slutförde "
                f"just TRUCK_03 i körningen {run_id}?",
                {"completed_jobs": value},
                "get_truck_performance"
            )

        comparison_metrics = [

            ("finished_products", "slutproduktionen"),

            ("ordered_units", "antal beställda enheter"),

            ("unfulfilled_units", "antal ej levererade enheter"),

            ("transport_jobs_created", "antal skapade transportuppdrag"),

            ("cross_area_transports", "antal transporter mellan områden"),

            ("fill_rate_pct", "fyllnadsgraden i procentenheter")
        ]

        for metric, label in comparison_metrics:

            reference = scenario_kpi(
                connection,
                reference_id,
                metric
            )

            alternative = scenario_kpi(
                connection,
                alternative_id,
                metric
            )

            add(
                "scenario_comparison",
                f"Hur förändrades {label} från referenskörningen "
                f"{reference_id} till alternativet {alternative_id}? "
                f"Ange alternativ minus referens.",
                {"difference": alternative - reference},
                "compare_simulations"
            )

    reference, alternative = scenarios

    alternative_config = alternative["config"]

    disruptions = alternative_config["disruptions"]

    line_stops = disruptions["line_stops"]

    truck_stops = disruptions["truck_stops"]

    if len(line_stops) != 1 or len(truck_stops) != 1:

        raise ValueError(
            "Holdout disruption must contain "
            "one line stop and one truck stop"
        )

    line_stop = line_stops[0]

    truck_stop = truck_stops[0]

    add(
        "root_cause",
        f"Vilken produktionslinje har ett konfigurerat "
        f"stopp i körningen {alternative_id}, "
        f"och hur lång är stoppets planerade varaktighet i minuter?",
        {
            "line_id": line_stop["line_id"],
            "duration_minutes": line_stop["duration_minutes"]
        },
        "analyze_disruptions"
    )

    add(
        "root_cause",
        f"Identifiera den konfigurerade truckstörningen "
        f"i körningen {alternative_id}. "
        f"Ange truck-ID och varaktighet i minuter.",
        {
            "truck_id": truck_stop["truck_id"],
            "duration_minutes": truck_stop["duration_minutes"]
        },
        "analyze_disruptions"
    )

    for scenario, hours in [
        (reference, 3),
        (alternative, 5)
    ]:

        config = deepcopy(scenario["config"])

        line_ids = [
            line["line_id"]
            for line in config["production_lines"]
        ]

        truck_ids = [
            truck["truck_id"]
            for truck in config["trucks"]
        ]

        overtime_config = apply_overtime(
            config,
            line_ids=line_ids,
            truck_ids=truck_ids,
            saturday_hours=hours
        )

        result = run_factory(
            overtime_config,
            duration_minutes=scenario["duration_minutes"]
        )

        add(
            "simulation",
            f"Simulera {hours} timmars lördagsövertid "
            f"för samtliga linjer och truckar i körningen "
            f"{scenario['run_id']}. Produktionsmålet är 1800. "
            f"Hur många färdiga produkter blir det totalt?",
            {
                "finished_products":
                    result["metrics"]["finished_products"]
            },
            "simulate_overtime"
        )

    optimization_cases = [

        (reference, 1650, 8, 85),

        (alternative, 1700, 6, 100)
    ]

    for scenario, target, hours, fill_rate in optimization_cases:

        optimization = optimize_saved_scenario(
            deepcopy(scenario),
            affected_line="LINE_01",
            production_target=target,
            max_saturday_hours=hours,
            minimum_fill_rate_pct=fill_rate
        )

        best = optimization["best_candidate"]

        expected = {

            "feasible": best is not None,

            "strategy_id": (
                best["strategy_id"]
                if best is not None else None
            ),

            "saturday_hours": (
                best["saturday_hours"]
                if best is not None else None
            )
        }

        add(
            "optimization",
            f"Optimera lördagsövertiden i körningen "
            f"{scenario['run_id']} med LINE_01 som "
            f"berörd linje. Produktionsmålet är {target}, "
            f"maximal övertid {hours} timmar och "
            f"lägsta fyllnadsgrad {fill_rate} procent. "
            f"Ange om en genomförbar strategi finns, "
            f"dess strategi-ID och antal lördagstimmar. "
            f"Ange null för strategi och timmar om ingen är genomförbar.",
            expected,
            "optimize_overtime"
        )

    original = run_factory(
        deepcopy(alternative_config),
        duration_minutes=alternative["duration_minutes"]
    )

    clean_config = deepcopy(alternative_config)

    clean_config["disruptions"]["line_stops"] = []

    clean_config["disruptions"]["truck_stops"] = []

    clean = run_factory(
        clean_config,
        duration_minutes=alternative["duration_minutes"]
    )

    for metric, field, label in [

        (
            "finished_products",
            "production_recovery",
            "färdiga produkter"
        ),

        (
            "delivered_units",
            "delivery_recovery",
            "levererade enheter"
        )
    ]:

        recovery = (

            clean["metrics"][metric]

            - original["metrics"][metric]
        )

        add(
            "root_cause",
            f"Hur många ytterligare {label} skulle "
            f"körningen {alternative_id} uppnå om "
            f"samtliga konfigurerade linje- och truckstopp "
            f"avlägsnades, med övriga förutsättningar oförändrade?",
            {field: recovery},
            "analyze_disruptions"
        )

    assert len(cases) == 30

    assert len({
        case["case_id"] for case in cases
    }) == 30

    assert len({
        case["question"] for case in cases
    }) == 30

    assert all(
        case["expected"]
        for case in cases
    )

    return cases, reference_id, alternative_id


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    factory_root = (
        project_root / "data" / "factory"
    )

    output_root = factory_root / "evaluation"

    output_path = output_root / "holdout_v1.json"

    manifest_path = (
        output_root / "holdout_manifest_v1.json"
    )

    if output_path.exists() or manifest_path.exists():

        raise ValueError(
            "Holdout already exists. "
            "Do not overwrite a frozen benchmark."
        )

    print("Generating holdout benchmark...")

    cases, reference_id, alternative_id = build_holdout(
        factory_root / "factory_twin.duckdb"
    )

    payload = json.dumps(
        cases,
        ensure_ascii=False,
        indent=2
    ).encode("utf-8")

    output_path.write_bytes(payload)

    manifest = {

        "reference_run_id": reference_id,

        "alternative_run_id": alternative_id,

        "total_cases": len(cases),

        "benchmark_sha256": sha256(
            payload
        ).hexdigest(),

        "categories": dict(
            Counter(
                case["category"]
                for case in cases
            )
        )
    }

    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(manifest, indent=2))

    print(f"\nBenchmark: {output_path}")