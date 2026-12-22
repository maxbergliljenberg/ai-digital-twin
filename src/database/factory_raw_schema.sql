CREATE SCHEMA IF NOT EXISTS factory_raw;


CREATE TABLE IF NOT EXISTS factory_raw.runs (

    run_id VARCHAR PRIMARY KEY,

    scenario_id VARCHAR NOT NULL,

    created_at_utc TIMESTAMPTZ NOT NULL,

    duration_minutes DOUBLE NOT NULL,

    event_count BIGINT NOT NULL,

    config_hash VARCHAR NOT NULL,

    bundle_hash VARCHAR NOT NULL,

    export_schema_version INTEGER NOT NULL,

    factory_schema_version INTEGER NOT NULL,

    data_source VARCHAR NOT NULL,

    config_json JSON NOT NULL,

    economics_json JSON,

    result_json JSON NOT NULL,

    loaded_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,

    CHECK (duration_minutes > 0),

    CHECK (event_count >= 0)

);


CREATE TABLE IF NOT EXISTS factory_raw.events (

    run_id VARCHAR NOT NULL,

    event_index BIGINT NOT NULL,

    event_type VARCHAR NOT NULL,

    time_minutes DOUBLE NOT NULL,

    event_json JSON NOT NULL,

    PRIMARY KEY (run_id, event_index),

    FOREIGN KEY (run_id)
        REFERENCES factory_raw.runs(run_id),

    CHECK (event_index > 0),

    CHECK (time_minutes >= 0)

);