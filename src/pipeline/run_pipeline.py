import json
import logging

from pathlib import Path

import duckdb

from src.pipeline.validate_raw import validate_run
from src.pipeline.load_raw import create_raw_tables, load_run
from src.pipeline.transform_staging import create_staging_views
from src.pipeline.build_warehouse import build_warehouse


logger = logging.getLogger(__name__)


def run_pipeline(project_root):

    project_root = Path(project_root)

    raw_root = project_root / "data" / "raw"
    processed = project_root / "data" / "processed"

    processed.mkdir(parents=True, exist_ok=True)

    directories = sorted(
        path for path in raw_root.iterdir()
        if path.is_dir()
    )

    if not directories:
        raise ValueError("No raw simulation data found")

    reports = [
        validate_run(directory)
        for directory in directories
    ]

    (processed / "quality_report.json").write_text(
        json.dumps(reports, indent=2),
        encoding="utf-8"
    )

    if any(not report["valid"] for report in reports):
        raise ValueError("Raw data validation failed")

    logger.info("Raw data validation completed")

    expected_events = sum(
        report["event_count"]
        for report in reports
    )

    loaded = 0
    skipped = 0

    with duckdb.connect(
        str(processed / "digital_twin.duckdb")
    ) as connection:

        create_raw_tables(connection)

        for directory in directories:

            status = load_run(connection, directory)

            if status == "loaded":
                loaded += 1
            else:
                skipped += 1

        logger.info("Raw data loaded")

        create_staging_views(connection)

        logger.info("Staging views created")

        build_warehouse(connection)

        logger.info("Data warehouse built")

        raw_count = connection.execute(
            "SELECT COUNT(*) FROM raw.events"
        ).fetchone()[0]

        staging_count = connection.execute(
            "SELECT COUNT(*) FROM staging.events"
        ).fetchone()[0]

        fact_tables = [
            "fact_production_events",
            "fact_customer_orders",
            "fact_supplier_deliveries",
            "fact_transport_events"
        ]

        warehouse_count = 0

        for table in fact_tables:

            warehouse_count += connection.execute(
                f"SELECT COUNT(*) FROM warehouse.{table}"
            ).fetchone()[0]

        if not (
            expected_events
            == raw_count
            == staging_count
            == warehouse_count
        ):

            raise ValueError(
                "Data reconciliation failed"
            )

    report = {
        "status": "success",
        "loaded_runs": loaded,
        "skipped_runs": skipped,
        "raw_events": raw_count,
        "staging_events": staging_count,
        "warehouse_events": warehouse_count
    }

    (processed / "pipeline_report.json").write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    logger.info("Pipeline completed successfully")

    return report


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    log_directory = (
        project_root / "data" / "processed"
    )

    log_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                log_directory / "pipeline.log",
                encoding="utf-8"
            )
        ]
    )

    try:

        result = run_pipeline(project_root)

        print(json.dumps(result, indent=2))

    except Exception:

        logger.exception("Pipeline failed")

        raise