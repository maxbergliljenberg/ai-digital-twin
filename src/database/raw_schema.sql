CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.simulation_runs (
    run_id VARCHAR PRIMARY KEY,
    scenario_id VARCHAR NOT NULL,
    schema_version INTEGER NOT NULL,
    event_count INTEGER NOT NULL,
    exported_at_utc TIMESTAMPTZ NOT NULL,
    config_hash VARCHAR NOT NULL,
    config_json JSON NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.events (
    event_id VARCHAR PRIMARY KEY,
    run_id VARCHAR NOT NULL,
    event_sequence INTEGER NOT NULL,
    time_minutes DOUBLE NOT NULL,
    event_type VARCHAR NOT NULL,
    quantity DOUBLE NOT NULL,
    event_payload JSON NOT NULL,

    FOREIGN KEY (run_id)
        REFERENCES raw.simulation_runs(run_id),

    UNIQUE (run_id, event_sequence)
);