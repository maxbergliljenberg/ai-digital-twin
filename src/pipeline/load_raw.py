import json

from pathlib import Path

import duckdb

from src.pipeline.validate_raw import validate_run


def create_raw_tables(connection):

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "raw_schema.sql"
    )

    connection.execute(
        schema_path.read_text(encoding="utf-8")
    )


def load_run(connection, run_directory):

    report = validate_run(run_directory)

    if not report["valid"]:

        raise ValueError(
            f"Invalid raw data: {report['errors']}"
        )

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

    run_id = metadata["run_id"]

    existing = connection.execute(
        """
        SELECT event_count, config_hash
        FROM raw.simulation_runs
        WHERE run_id = ?
        """,
        [run_id]
    ).fetchone()

    if existing is not None:

        actual_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM raw.events
            WHERE run_id = ?
            """,
            [run_id]
        ).fetchone()[0]

        if (
            existing[0] != metadata["event_count"]
            or existing[1] != metadata["config_hash"]
            or actual_count != len(events)
        ):
            raise ValueError("Existing run does not match raw data")

        return "skipped"

    connection.execute("BEGIN TRANSACTION")

    try:

        connection.execute(
            """
            INSERT INTO raw.simulation_runs
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                metadata["scenario_id"],
                metadata["schema_version"],
                metadata["event_count"],
                metadata["exported_at_utc"],
                metadata["config_hash"],
                json.dumps(metadata["config"])
            ]
        )

        records = [
            (
                event["event_id"],
                run_id,
                event["event_sequence"],
                event["time_minutes"],
                event["event_type"],
                event["quantity"],
                json.dumps(event)
            )
            for event in events
        ]

        if records:

            connection.executemany(
                """
                INSERT INTO raw.events
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                records
            )

        connection.execute("COMMIT")

    except Exception:

        connection.execute("ROLLBACK")

        raise

    return "loaded"


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    raw_root = project_root / "data" / "raw"

    database_path = (
        project_root
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    with duckdb.connect(str(database_path)) as connection:

        create_raw_tables(connection)

        for directory in sorted(raw_root.iterdir()):

            if directory.is_dir():

                status = load_run(connection, directory)

                print(f"{directory.name}: {status}")

        print(
            "Database runs:",
            connection.execute(
                "SELECT COUNT(*) FROM raw.simulation_runs"
            ).fetchone()[0]
        )

        print(
            "Database events:",
            connection.execute(
                "SELECT COUNT(*) FROM raw.events"
            ).fetchone()[0]
        )