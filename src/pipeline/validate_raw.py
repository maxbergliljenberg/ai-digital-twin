import json
import hashlib
import math

from pathlib import Path


VALID_EVENT_TYPES = {
    "production_completed",
    "material_shortage",
    "production_resumed",
    "transport_started",
    "transport_completed",
    "material_delivery",
    "supplier_delivery_cancelled",
    "customer_order"
}


def is_valid_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def validate_run(run_directory):

    run_directory = Path(run_directory)

    errors = []

    report = {
        "run_id": run_directory.name,
        "scenario_id": None,
        "event_count": 0,
        "valid": False,
        "errors": errors
    }

    try:

        metadata = json.loads(
            (run_directory / "metadata.json").read_text(
                encoding="utf-8"
            )
        )

        events = [
            json.loads(line)
            for line in (run_directory / "events.jsonl")
            .read_text(encoding="utf-8").splitlines()
        ]

    except (OSError, json.JSONDecodeError) as error:

        errors.append(str(error))
        return report

    if not isinstance(metadata, dict):

        errors.append("Invalid metadata format")
        return report

    report["scenario_id"] = metadata.get("scenario_id")
    report["event_count"] = len(events)

    if metadata.get("event_count") != len(events):
        errors.append("Incorrect event count")

    if metadata.get("run_id") != run_directory.name:
        errors.append("Incorrect run ID")

    if metadata.get("schema_version") != 1:
        errors.append("Unsupported schema version")

    config_json = json.dumps(
        metadata.get("config"),
        sort_keys=True
    )

    config_hash = hashlib.sha256(
        config_json.encode("utf-8")
    ).hexdigest()

    if metadata.get("config_hash") != config_hash:
        errors.append("Configuration hash mismatch")

    try:

        simulation = metadata["config"]["simulation"]

        duration = (
            simulation["operating_days"]
            * simulation["minutes_per_day"]
        )

        if not is_valid_number(duration) or duration <= 0:
            raise ValueError("Invalid simulation duration")

    except (KeyError, TypeError, ValueError):

        errors.append("Invalid simulation configuration")
        return report

    seen_ids = set()
    previous_time = -1

    for sequence, event in enumerate(events, start=1):

        if not isinstance(event, dict):

            errors.append(f"Event {sequence}: invalid format")
            continue

        event_id = event.get("event_id")
        event_type = event.get("event_type")
        event_time = event.get("time_minutes")
        quantity = event.get("quantity")

        if not isinstance(event_id, str):

            errors.append(f"Event {sequence}: missing event ID")

        elif event_id in seen_ids:

            errors.append(f"Event {sequence}: duplicate event ID")

        else:
            seen_ids.add(event_id)

        if event.get("event_sequence") != sequence:

            errors.append(f"Event {sequence}: incorrect sequence")

        if event.get("run_id") != report["run_id"]:

            errors.append(f"Event {sequence}: incorrect run ID")

        if event.get("scenario_id") != report["scenario_id"]:

            errors.append(f"Event {sequence}: incorrect scenario ID")

        if (
            not isinstance(event_type, str)
            or event_type not in VALID_EVENT_TYPES
        ):

            errors.append(f"Event {sequence}: invalid event type")

        if (
            not is_valid_number(event_time)
            or not 0 <= event_time <= duration
        ):

            errors.append(f"Event {sequence}: invalid timestamp")

        else:

            if event_time < previous_time:

                errors.append(
                    f"Event {sequence}: incorrect time order"
                )

            previous_time = event_time

        if (
            not is_valid_number(quantity)
            or quantity < 0
        ):

            errors.append(f"Event {sequence}: invalid quantity")

        if event_type == "customer_order":

            delivered = event.get("delivered_quantity")
            unfulfilled = event.get("unfulfilled_quantity")

            if not all(
                is_valid_number(value) and value >= 0
                for value in [quantity, delivered, unfulfilled]
            ):

                errors.append(
                    f"Event {sequence}: invalid order quantities"
                )

            elif delivered + unfulfilled != quantity:

                errors.append(
                    f"Event {sequence}: inconsistent customer order"
                )

    report["valid"] = len(errors) == 0

    return report


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    raw_root = project_root / "data" / "raw"

    reports = []

    for directory in sorted(raw_root.iterdir()):

        if directory.is_dir():

            report = validate_run(directory)

            reports.append(report)

            print(
                report["scenario_id"],
                report["event_count"],
                f"Valid: {report['valid']}"
            )

    report_path = (
        project_root
        / "data"
        / "processed"
        / "quality_report.json"
    )

    report_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path.write_text(
        json.dumps(reports, indent=2),
        encoding="utf-8"
    )

    print("Quality report saved")

    if any(not report["valid"] for report in reports):
        raise SystemExit(1)