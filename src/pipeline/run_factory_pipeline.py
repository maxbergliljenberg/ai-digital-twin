import json
import logging

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import duckdb

from src.pipeline.export_factory_run import write_json

from src.pipeline.validate_factory_raw import (
    validate_factory_exports
)

from src.pipeline.load_factory_raw import (
    load_factory_runs
)

from src.pipeline.transform_factory_staging import (
    build_factory_staging
)

from src.pipeline.build_factory_dimensions import (
    build_factory_dimensions
)

from src.pipeline.build_factory_facts import (
    build_factory_facts
)

from src.pipeline.build_factory_analytics import (
    build_factory_analytics
)

from src.pipeline.build_factory_operational_analytics import (
    build_operational_analytics
)


logger = logging.getLogger(__name__)


def run_factory_pipeline(project_root):

    project_root = Path(project_root)

    factory_root = (
        project_root / "data" / "factory"
    )

    raw_root = factory_root / "raw"

    database_path = (
        factory_root / "factory_twin.duckdb"
    )

    quality_root = factory_root / "quality"

    quality_root.mkdir(
        parents=True,
        exist_ok=True
    )

    report_path = (
        quality_root / "factory_pipeline_report.json"
    )

    start = perf_counter()

    report = {

        "status": "running",

        "started_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "stages": {}
    }

    current_stage = "raw_validation"

    try:

        logger.info("Starting factory pipeline")

        validation = validate_factory_exports(
            raw_root
        )

        write_json(
            quality_root / "factory_raw_quality.json",
            validation
        )

        report["stages"][
            current_stage
        ] = validation

        if validation["status"] != "success":

            raise ValueError(
                "Factory raw data validation failed"
            )

        logger.info(
            "Raw validation completed"
        )

        with duckdb.connect(
            str(database_path)
        ) as connection:

            stages = [

                (
                    "raw_loading",

                    lambda: load_factory_runs(
                        connection,
                        raw_root
                    )
                ),

                (
                    "staging",

                    lambda: build_factory_staging(
                        connection
                    )
                ),

                (
                    "dimensions",

                    lambda: build_factory_dimensions(
                        connection
                    )
                ),

                (
                    "facts",

                    lambda: build_factory_facts(
                        connection
                    )
                ),

                (
                    "analytics",

                    lambda: build_factory_analytics(
                        connection
                    )
                ),

                (
                    "operational_analytics",

                    lambda: build_operational_analytics(
                        connection
                    )
                )

            ]

            for stage_name, stage_function in stages:

                current_stage = stage_name

                logger.info(
                    "Running stage: %s",
                    current_stage
                )

                stage_result = stage_function()

                report["stages"][
                    current_stage
                ] = stage_result

                if stage_result.get("status") != "success":

                    raise ValueError(
                        f"Stage failed: {current_stage}"
                    )

                if current_stage == "raw_loading":

                    if (
                        stage_result["total_runs"]
                        != validation["valid_runs"]

                        or stage_result["total_events"]
                        != validation["validated_events"]
                    ):

                        raise ValueError(
                            "Raw source and database "
                            "reconciliation failed"
                        )

                logger.info(
                    "Completed stage: %s",
                    current_stage
                )

        current_stage = "final_reconciliation"

        raw_events = report["stages"][
            "raw_loading"
        ]["total_events"]

        staging_events = report["stages"][
            "staging"
        ]["staging_events"]

        warehouse_events = report["stages"][
            "facts"
        ]["warehouse_events"]

        if not (
            raw_events
            == staging_events
            == warehouse_events
        ):

            raise ValueError(
                "Final pipeline reconciliation failed"
            )

        report["raw_events"] = raw_events

        report["staging_events"] = staging_events

        report["warehouse_events"] = warehouse_events

        report["status"] = "success"

        logger.info(
            "Factory pipeline completed successfully"
        )

    except Exception as error:

        report["status"] = "failed"

        report["failed_stage"] = current_stage

        report["error"] = str(error)

        logger.exception(
            "Factory pipeline failed at stage: %s",
            current_stage
        )

        raise

    finally:

        report["completed_at_utc"] = datetime.now(
            timezone.utc
        ).isoformat()

        report["duration_seconds"] = round(
            perf_counter() - start,
            4
        )

        write_json(
            report_path,
            report
        )

    return report


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,

        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(message)s"
        )
    )

    project_root = Path(
        __file__
    ).resolve().parents[2]

    result = run_factory_pipeline(
        project_root
    )

    print(
        json.dumps(
            result,
            indent=2
        )
    )