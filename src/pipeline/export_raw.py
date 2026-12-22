import json
import hashlib

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import yaml

from src.simulation.scenarios import (
    run_scenario,
    build_standard_scenarios
)


def export_scenario(scenario_id, config, raw_root):

    result = run_scenario(config)

    events = result["events"]
    scenario_config = result["config"]

    run_id = uuid4().hex

    run_directory = Path(raw_root) / run_id

    run_directory.mkdir(
        parents=True,
        exist_ok=False
    )

    config_json = json.dumps(
        scenario_config,
        sort_keys=True
    )

    config_hash = hashlib.sha256(
        config_json.encode("utf-8")
    ).hexdigest()

    with open(
        run_directory / "events.jsonl",
        "w",
        encoding="utf-8"
    ) as file:

        for sequence, event in enumerate(events, start=1):

            record = {
                **event,
                "run_id": run_id,
                "scenario_id": scenario_id,
                "event_sequence": sequence,
                "event_id": f"{run_id}-{sequence:06d}"
            }

            file.write(
                json.dumps(record, ensure_ascii=False)
                + "\n"
            )

    metadata = {
        "schema_version": 1,
        "run_id": run_id,
        "scenario_id": scenario_id,
        "event_count": len(events),
        "exported_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "config_hash": config_hash,
        "config": scenario_config
    }

    with open(
        run_directory / "metadata.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(f"{scenario_id}: {len(events)} events exported")

    return run_directory


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    with open(
        project_root / "config" / "simulation.yaml",
        encoding="utf-8"
    ) as file:

        config = yaml.safe_load(file)

    scenarios = build_standard_scenarios(config)

    raw_root = project_root / "data" / "raw"

    for scenario_id, scenario_config in scenarios.items():

        export_scenario(
            scenario_id,
            scenario_config,
            raw_root
        )