import json

from src.pipeline.export_raw import export_scenario
from src.pipeline.validate_raw import validate_run


def make_test_export(tmp_path):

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

    return export_scenario(
        "test",
        config,
        tmp_path
    )


def test_valid_raw_data(tmp_path):

    directory = make_test_export(tmp_path)

    report = validate_run(directory)

    assert report["valid"] is True
    assert report["errors"] == []


def test_duplicate_event_id(tmp_path):

    directory = make_test_export(tmp_path)

    path = directory / "events.jsonl"

    events = [
        json.loads(line)
        for line in path.read_text(
            encoding="utf-8"
        ).splitlines()
    ]

    events[1]["event_id"] = events[0]["event_id"]

    path.write_text(
        "\n".join(
            json.dumps(event) for event in events
        ) + "\n",
        encoding="utf-8"
    )

    report = validate_run(directory)

    assert report["valid"] is False

    assert any(
        "duplicate event ID" in error
        for error in report["errors"]
    )