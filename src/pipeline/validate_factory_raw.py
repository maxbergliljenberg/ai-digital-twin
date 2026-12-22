import hashlib
import json
import math
import re

from pathlib import Path

from src.pipeline.export_factory_run import write_json


REQUIRED_FILES = {
    "metadata.json",
    "config.json",
    "economics.json",
    "events.jsonl",
    "result.json"
}


def require(condition, message):

    if not condition:

        raise ValueError(message)


def valid_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def reject_constant(value):

    raise ValueError(
        f"Invalid JSON constant: {value}"
    )


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8"),
        parse_constant=reject_constant
    )


def validate_factory_run(run_folder):

    run_folder = Path(run_folder)

    for filename in REQUIRED_FILES:

        require(
            (run_folder / filename).is_file(),
            f"Missing required file: {filename}"
        )

    metadata = read_json(
        run_folder / "metadata.json"
    )

    config = read_json(
        run_folder / "config.json"
    )

    economics = read_json(
        run_folder / "economics.json"
    )

    result = read_json(
        run_folder / "result.json"
    )

    require(
        isinstance(metadata, dict),
        "Invalid metadata"
    )

    require(
        isinstance(config, dict),
        "Invalid configuration"
    )

    require(
        isinstance(result, dict),
        "Invalid result snapshot"
    )

    require(
        economics is None
        or isinstance(economics, dict),
        "Invalid economic assumptions"
    )

    run_id = metadata.get("run_id")

    require(
        isinstance(run_id, str)
        and re.fullmatch(r"[0-9a-f]{32}", run_id)
        and run_id == run_folder.name,
        "Invalid run ID"
    )

    require(
        metadata.get("export_schema_version") == 1,
        "Unsupported export schema version"
    )

    require(
        metadata.get("factory_schema_version")
        == config.get("schema_version") == 3,
        "Invalid factory schema version"
    )

    scenario_id = metadata.get("scenario_id")

    require(
        isinstance(scenario_id, str)
        and bool(scenario_id.strip()),
        "Invalid scenario ID"
    )

    require(
        metadata.get("data_source")
        == "synthetic_simulation",
        "Invalid data source"
    )

    actual_hash = hashlib.sha256(
        (run_folder / "config.json").read_bytes()
    ).hexdigest()

    require(
        actual_hash == metadata.get("config_hash"),
        "Configuration hash mismatch"
    )

    duration = metadata.get("duration_minutes")

    require(
        valid_number(duration)
        and duration > 0,
        "Invalid simulation duration"
    )

    require(
        result.get("duration_minutes") == duration,
        "Simulation duration mismatch"
    )

    expected_count = metadata.get("event_count")

    require(
        type(expected_count) is int
        and expected_count >= 0,
        "Invalid expected event count"
    )

    event_count = 0

    previous_time = 0

    calculated_metrics = {
        "finished_products": 0,
        "transport_jobs_created": 0,
        "completed_transports": 0,
        "customer_orders": 0
    }

    with (run_folder / "events.jsonl").open(
        encoding="utf-8"
    ) as file:

        for record_number, row in enumerate(
            file,
            start=1
        ):

            record = json.loads(
                row,
                parse_constant=reject_constant
            )

            require(
                isinstance(record, dict),
                "Invalid event record"
            )

            require(
                record.get("run_id") == run_id,
                "Event run ID mismatch"
            )

            require(
                type(record.get("event_index")) is int
                and record["event_index"] == record_number,
                "Invalid event index"
            )

            event = record.get("event")

            require(
                isinstance(event, dict),
                "Invalid event payload"
            )

            time = event.get("time_minutes")

            require(
                valid_number(time)
                and 0 <= time <= duration,
                "Invalid event time"
            )

            require(
                time >= previous_time,
                "Events are not chronological"
            )

            event_type = event.get("event_type")

            require(
                isinstance(event_type, str)
                and bool(event_type.strip()),
                "Invalid event type"
            )

            if event_type == "production_completed":

                require(
                    isinstance(
                        event.get("is_final_line"),
                        bool
                    ),
                    "Invalid production event"
                )

                quantity = event.get("quantity")

                require(
                    type(quantity) is int
                    and quantity > 0,
                    "Invalid production quantity"
                )

                if event["is_final_line"]:

                    calculated_metrics[
                        "finished_products"
                    ] += quantity

            elif event_type == "transport_job_created":

                calculated_metrics[
                    "transport_jobs_created"
                ] += 1

            elif event_type == "transport_completed":

                calculated_metrics[
                    "completed_transports"
                ] += 1

            elif event_type == "customer_order":

                calculated_metrics[
                    "customer_orders"
                ] += 1

            previous_time = time

            event_count += 1

    require(
        event_count == expected_count,
        "Event count mismatch"
    )

    stored_metrics = result.get("metrics")

    require(
        isinstance(stored_metrics, dict),
        "Missing simulation metrics"
    )

    for metric, calculated_value in calculated_metrics.items():

        require(
            valid_number(stored_metrics.get(metric))
            and stored_metrics[metric] == calculated_value,
            f"Metric mismatch: {metric}"
        )

    return {
        "run_id": run_id,
        "scenario_id": scenario_id,
        "status": "valid",
        "event_count": event_count,
        "reconciled_metrics": calculated_metrics
    }


def validate_factory_exports(raw_root):

    raw_root = Path(raw_root)

    results = []

    folders = (
        sorted(raw_root.iterdir())
        if raw_root.is_dir()
        else []
    )

    for folder in folders:

        if not folder.is_dir():

            continue

        if folder.name.startswith("."):

            continue

        try:

            validation = validate_factory_run(
                folder
            )

            results.append(validation)

        except (ValueError, TypeError, KeyError, OSError) as error:

            results.append({
                "run_id": folder.name,
                "status": "invalid",
                "error": str(error)
            })

    valid_runs = sum(
        item["status"] == "valid"
        for item in results
    )

    invalid_runs = len(results) - valid_runs

    validated_events = sum(
        item.get("event_count", 0)
        for item in results
    )

    return {
        "status": (
            "success"
            if results and invalid_runs == 0
            else "failed"
        ),
        "total_runs": len(results),
        "valid_runs": valid_runs,
        "invalid_runs": invalid_runs,
        "validated_events": validated_events,
        "runs": results
    }


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    raw_root = (
        project_root / "data" / "factory" / "raw"
    )

    report = validate_factory_exports(raw_root)

    report_path = (
        project_root
        / "data"
        / "factory"
        / "quality"
        / "factory_raw_quality.json"
    )

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    write_json(report_path, report)

    print(
        json.dumps(
            report,
            indent=2
        )
    )

    print(f"\nQuality report: {report_path}")

    if report["status"] != "success":

        raise SystemExit(1)