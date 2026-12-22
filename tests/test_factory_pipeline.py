import json

from pathlib import Path

import pytest

from src.simulation.factory_engine import (
    load_factory_config,
    run_factory
)

from src.pipeline.export_factory_run import (
    export_factory_run,
    write_json
)

from src.pipeline.run_factory_pipeline import (
    run_factory_pipeline
)


@pytest.fixture(scope="module")
def reference_data():

    project_root = Path(
        __file__
    ).resolve().parents[1]

    config = load_factory_config(
        project_root / "config" / "factory.yaml"
    )

    result = run_factory(
        config,
        duration_minutes=120
    )

    return config, result


@pytest.fixture
def saved_run(tmp_path, reference_data):

    config, result = reference_data

    return export_factory_run(
        config=config,

        result=result,

        raw_root=(
            tmp_path
            / "data"
            / "factory"
            / "raw"
        ),

        scenario_id="reference"
    )


def test_complete_factory_pipeline(
    tmp_path,
    saved_run,
    reference_data
):

    _, simulation = reference_data

    report = run_factory_pipeline(
        tmp_path
    )

    assert report["status"] == "success"

    assert report["raw_events"] == len(
        simulation["events"]
    )

    assert (
        report["raw_events"]
        == report["staging_events"]
        == report["warehouse_events"]
    )

    assert report["stages"][
        "analytics"
    ]["kpi_checks"] == 16


def test_pipeline_idempotency(
    tmp_path,
    saved_run
):

    first = run_factory_pipeline(
        tmp_path
    )

    second = run_factory_pipeline(
        tmp_path
    )

    assert first["stages"][
        "raw_loading"
    ]["loaded_runs"] == 1

    assert second["stages"][
        "raw_loading"
    ]["loaded_runs"] == 0

    assert second["stages"][
        "raw_loading"
    ]["skipped_runs"] == 1

    assert (
        first["warehouse_events"]
        == second["warehouse_events"]
    )


def test_incremental_factory_pipeline(
    tmp_path,
    saved_run,
    reference_data
):

    run_factory_pipeline(tmp_path)

    config, result = reference_data

    export_factory_run(
        config=config,

        result=result,

        raw_root=saved_run.parent,

        scenario_id="alternative"
    )

    report = run_factory_pipeline(
        tmp_path
    )

    raw = report["stages"]["raw_loading"]

    assert raw["loaded_runs"] == 1

    assert raw["skipped_runs"] == 1

    assert raw["total_runs"] == 2

    assert report["warehouse_events"] == (
        2 * len(result["events"])
    )


def test_invalid_raw_stops_pipeline(
    tmp_path,
    saved_run
):

    (saved_run / "metadata.json").unlink()

    with pytest.raises(
        ValueError,
        match="Factory raw data validation failed"
    ):

        run_factory_pipeline(tmp_path)

    report_path = (
        tmp_path
        / "data"
        / "factory"
        / "quality"
        / "factory_pipeline_report.json"
    )

    report = json.loads(
        report_path.read_text(
            encoding="utf-8"
        )
    )

    assert report["status"] == "failed"

    assert report["failed_stage"] == (
        "raw_validation"
    )

    assert "raw_loading" not in report["stages"]


def test_pipeline_report_created(
    tmp_path,
    saved_run
):

    run_factory_pipeline(tmp_path)

    report_path = (
        tmp_path
        / "data"
        / "factory"
        / "quality"
        / "factory_pipeline_report.json"
    )

    assert report_path.exists()

    report = json.loads(
        report_path.read_text(
            encoding="utf-8"
        )
    )

    assert report["status"] == "success"

    assert len(report["stages"]) == 7

    assert report["duration_seconds"] >= 0


def test_modified_run_stops_pipeline(
    tmp_path,
    saved_run
):

    run_factory_pipeline(tmp_path)

    write_json(
        saved_run / "economics.json",

        {"modified": True}
    )

    with pytest.raises(
        ValueError,
        match="Previously loaded run has been modified"
    ):

        run_factory_pipeline(tmp_path)


def test_old_database_is_untouched(
    tmp_path,
    saved_run
):

    old_database = (
        tmp_path
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    old_database.parent.mkdir(
        parents=True
    )

    original_content = b"old database placeholder"

    old_database.write_bytes(
        original_content
    )

    run_factory_pipeline(tmp_path)

    assert old_database.read_bytes() == (
        original_content
    )