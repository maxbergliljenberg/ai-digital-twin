import hashlib
import json
import math
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.analytics.factory_economics import (
    load_economic_assumptions
)


def write_json(path, data):

    content = json.dumps(
        data,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False
    ) + "\n"

    path.write_bytes(content.encode("utf-8"))


def validate_export_result(result):

    duration = result["duration_minutes"]

    if (
        not isinstance(duration, (int, float))
        or isinstance(duration, bool)
        or not math.isfinite(duration)
        or duration <= 0
    ):
        raise ValueError("Invalid simulation duration")

    events = result["events"]

    if not isinstance(events, list):
        raise ValueError("Events must be a list")

    previous_time = 0

    for event in events:

        time = event["time_minutes"]

        if (
            not isinstance(time, (int, float))
            or isinstance(time, bool)
            or not math.isfinite(time)
            or not 0 <= time <= duration
        ):
            raise ValueError("Invalid event time")

        if time < previous_time:
            raise ValueError("Events are not chronological")

        if not event.get("event_type"):
            raise ValueError("Missing event type")

        previous_time = time


def export_factory_run(
    config,
    result,
    raw_root,
    scenario_id="custom",
    economic_assumptions=None
):

    if (
        not isinstance(scenario_id, str)
        or not scenario_id.strip()
    ):
        raise ValueError("Invalid scenario ID")

    validate_export_result(result)

    raw_root = Path(raw_root)

    raw_root.mkdir(
        parents=True,
        exist_ok=True
    )

    run_id = uuid4().hex

    output_folder = raw_root / run_id

    events = result["events"]

    snapshot = {
        key: value
        for key, value in result.items()
        if key != "events"
    }

    with tempfile.TemporaryDirectory(
        dir=raw_root,
        prefix=".tmp-"
    ) as temporary_directory:

        staging = Path(temporary_directory) / "run"

        staging.mkdir()

        write_json(
            staging / "config.json",
            config
        )

        config_hash = hashlib.sha256(
            (staging / "config.json").read_bytes()
        ).hexdigest()

        write_json(
            staging / "economics.json",
            economic_assumptions
        )

        write_json(
            staging / "result.json",
            snapshot
        )

        with (staging / "events.jsonl").open(
            "w",
            encoding="utf-8",
            newline="\n"
        ) as file:

            for index, event in enumerate(
                events,
                start=1
            ):

                record = {
                    "run_id": run_id,
                    "event_index": index,
                    "event": event
                }

                file.write(
                    json.dumps(
                        record,
                        ensure_ascii=False,
                        allow_nan=False
                    ) + "\n"
                )

        metadata = {
            "export_schema_version": 1,
            "factory_schema_version": config.get(
                "schema_version"
            ),
            "run_id": run_id,
            "scenario_id": scenario_id,
            "created_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "duration_minutes": result[
                "duration_minutes"
            ],
            "event_count": len(events),
            "config_hash": config_hash,
            "data_source": "synthetic_simulation"
        }

        write_json(
            staging / "metadata.json",
            metadata
        )

        staging.rename(output_folder)

    return output_folder


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    config = load_factory_config(
        project_root / "config" / "factory.yaml"
    )

    economics = load_economic_assumptions(
        project_root
        / "config"
        / "factory_economics.yaml"
    )

    duration = (
        config["simulation"]["operating_days"]
        * config["simulation"]["minutes_per_day"]
    )

    result = run_factory(
        config,
        duration_minutes=duration
    )

    output_folder = export_factory_run(
        config=config,
        result=result,
        raw_root=project_root
        / "data"
        / "factory"
        / "raw",
        scenario_id="reference",
        economic_assumptions=economics
    )

    print("Factory run exported successfully")

    print(f"Run ID: {output_folder.name}")

    print(f"Events: {len(result['events'])}")

    print(f"Output: {output_folder}")