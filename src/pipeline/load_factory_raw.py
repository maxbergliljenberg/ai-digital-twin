import hashlib
import json

from pathlib import Path

import duckdb
import pandas as pd

from src.pipeline.validate_factory_raw import (
    REQUIRED_FILES,
    read_json,
    validate_factory_exports
)


def create_raw_schema(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "factory_raw_schema.sql"
    )

    connection.execute(
        schema_path.read_text(
            encoding="utf-8"
        )
    )


def calculate_bundle_hash(run_folder):

    fingerprint = hashlib.sha256()

    for filename in sorted(REQUIRED_FILES):

        file_hash = hashlib.sha256(
            (run_folder / filename).read_bytes()
        ).hexdigest()

        fingerprint.update(
            filename.encode("utf-8")
        )

        fingerprint.update(
            file_hash.encode("utf-8")
        )

    return fingerprint.hexdigest()


def read_event_batch(run_folder):

    records = []

    with (run_folder / "events.jsonl").open(
        encoding="utf-8"
    ) as file:

        for row in file:

            record = json.loads(row)

            event = record["event"]

            records.append({
                "run_id": record["run_id"],
                "event_index": record["event_index"],
                "event_type": event["event_type"],
                "time_minutes": event["time_minutes"],
                "event_json": json.dumps(
                    event,
                    ensure_ascii=False
                )
            })

    return pd.DataFrame(
        records,
        columns=[
            "run_id",
            "event_index",
            "event_type",
            "time_minutes",
            "event_json"
        ]
    )


def insert_factory_run(
    connection,
    run_folder,
    bundle_hash
):

    metadata = read_json(
        run_folder / "metadata.json"
    )

    config_json = (
        run_folder / "config.json"
    ).read_text(encoding="utf-8")

    economics_json = (
        run_folder / "economics.json"
    ).read_text(encoding="utf-8")

    result_json = (
        run_folder / "result.json"
    ).read_text(encoding="utf-8")

    connection.execute(
        """
        INSERT INTO factory_raw.runs (

            run_id,
            scenario_id,
            created_at_utc,
            duration_minutes,
            event_count,
            config_hash,
            bundle_hash,
            export_schema_version,
            factory_schema_version,
            data_source,
            config_json,
            economics_json,
            result_json

        )

        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            CAST(? AS JSON),
            CAST(? AS JSON),
            CAST(? AS JSON)
        )
        """,
        [
            metadata["run_id"],
            metadata["scenario_id"],
            metadata["created_at_utc"],
            metadata["duration_minutes"],
            metadata["event_count"],
            metadata["config_hash"],
            bundle_hash,
            metadata["export_schema_version"],
            metadata["factory_schema_version"],
            metadata["data_source"],
            config_json,
            economics_json,
            result_json
        ]
    )

    events = read_event_batch(run_folder)

    if not events.empty:

        connection.register(
            "factory_event_batch",
            events
        )

        try:

            connection.execute(
                """
                INSERT INTO factory_raw.events

                SELECT
                    run_id,
                    event_index,
                    event_type,
                    time_minutes,
                    CAST(event_json AS JSON)

                FROM factory_event_batch
                """
            )

        finally:

            connection.unregister(
                "factory_event_batch"
            )


def load_factory_runs(connection, raw_root):

    raw_root = Path(raw_root)

    validation = validate_factory_exports(
        raw_root
    )

    if validation["status"] != "success":

        raise ValueError(
            "Raw data validation failed: "
            + json.dumps(validation)
        )

    create_raw_schema(connection)

    loaded_runs = 0

    skipped_runs = 0

    connection.execute("BEGIN TRANSACTION")

    try:

        for run in validation["runs"]:

            run_id = run["run_id"]

            run_folder = raw_root / run_id

            bundle_hash = calculate_bundle_hash(
                run_folder
            )

            existing = connection.execute(
                """
                SELECT bundle_hash

                FROM factory_raw.runs

                WHERE run_id = ?
                """,
                [run_id]
            ).fetchone()

            if existing is not None:

                if existing[0] != bundle_hash:

                    raise ValueError(
                        f"Previously loaded run has "
                        f"been modified: {run_id}"
                    )

                skipped_runs += 1

                continue

            insert_factory_run(
                connection,
                run_folder,
                bundle_hash
            )

            loaded_runs += 1

        mismatches = connection.execute(
            """
            SELECT COUNT(*)

            FROM factory_raw.runs AS r

            LEFT JOIN (

                SELECT
                    run_id,
                    COUNT(*) AS actual_events

                FROM factory_raw.events

                GROUP BY run_id

            ) AS e

                ON r.run_id = e.run_id

            WHERE r.event_count
                <> COALESCE(e.actual_events, 0)
            """
        ).fetchone()[0]

        if mismatches != 0:

            raise ValueError(
                "Database event reconciliation failed"
            )

        total_runs = connection.execute(
            """
            SELECT COUNT(*)
            FROM factory_raw.runs
            """
        ).fetchone()[0]

        total_events = connection.execute(
            """
            SELECT COUNT(*)
            FROM factory_raw.events
            """
        ).fetchone()[0]

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return {
        "status": "success",
        "loaded_runs": loaded_runs,
        "skipped_runs": skipped_runs,
        "total_runs": total_runs,
        "total_events": total_events
    }


if __name__ == "__main__":

    project_root = Path(
        __file__
    ).resolve().parents[2]

    raw_root = (
        project_root / "data" / "factory" / "raw"
    )

    database_path = (
        project_root
        / "data"
        / "factory"
        / "factory_twin.duckdb"
    )

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with duckdb.connect(
        str(database_path)
    ) as connection:

        result = load_factory_runs(
            connection,
            raw_root
        )

        print(json.dumps(result, indent=2))

        event_summary = connection.execute(
            """
            SELECT
                event_type,
                COUNT(*) AS event_count

            FROM factory_raw.events

            GROUP BY event_type

            ORDER BY event_count DESC
            """
        ).df()

        print("\nEvent summary:")

        print(
            event_summary.to_string(index=False)
        )

    print(f"\nDatabase: {database_path}")