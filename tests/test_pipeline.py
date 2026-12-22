from src.pipeline.export_raw import export_scenario
from src.pipeline.run_pipeline import run_pipeline


def test_complete_pipeline(tmp_path):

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

    export_scenario(
        "test",
        config,
        tmp_path / "data" / "raw"
    )

    first_run = run_pipeline(tmp_path)
    second_run = run_pipeline(tmp_path)

    assert first_run["status"] == "success"
    assert first_run["loaded_runs"] == 1

    assert first_run["raw_events"] == 6
    assert first_run["staging_events"] == 6
    assert first_run["warehouse_events"] == 6

    assert second_run["loaded_runs"] == 0
    assert second_run["skipped_runs"] == 1