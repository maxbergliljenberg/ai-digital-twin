import json

from src.pipeline.export_raw import export_scenario


def test_raw_export(tmp_path):

    config = {
        "simulation": {
            "operating_days": 1,
            "minutes_per_day": 30
        },
        "production": {
            "lines": [
                {
                    "line_id": "LINE_01",
                    "cycle_time_minutes": 5,
                    "material_per_unit": 1
                }
            ]
        },
        "inventory": {
            "initial_raw_material": 100
        }
    }

    directory = export_scenario(
        "test",
        config,
        tmp_path
    )

    metadata = json.loads(
        (directory / "metadata.json").read_text(
            encoding="utf-8"
        )
    )

    events = [
        json.loads(line)
        for line in (directory / "events.jsonl")
        .read_text(encoding="utf-8").splitlines()
    ]

    assert metadata["event_count"] == 6
    assert len(events) == 6

    assert len({
        event["event_id"] for event in events
    }) == 6

    assert all(
        event["run_id"] == metadata["run_id"]
        for event in events
    )