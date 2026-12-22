import hashlib
import json
import math

from pathlib import Path

import duckdb
import yaml


def create_financial_model(connection, assumptions):

    fields = [
        "selling_price_per_unit",
        "standard_material_cost_per_unit",
        "standard_production_cost_per_unit",
        "standard_logistics_cost_per_unit"
    ]

    for field in fields:

        value = assumptions[field]

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or value < 0
        ):

            raise ValueError(f"Invalid financial value: {field}")

    if assumptions["selling_price_per_unit"] <= 0:

        raise ValueError("Selling price must be positive")

    if not assumptions["currency"].strip():

        raise ValueError("Invalid currency")

    schema_path = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "database"
        / "financial_schema.sql"
    )

    connection.execute(
        schema_path.read_text(encoding="utf-8")
    )

    assumption_id = hashlib.sha256(
        json.dumps(
            assumptions,
            sort_keys=True
        ).encode("utf-8")
    ).hexdigest()

    connection.execute(
        """
        INSERT INTO analytics.financial_assumptions
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT DO NOTHING
        """,
        [
            assumption_id,
            assumptions["currency"],
            *[assumptions[field] for field in fields]
        ]
    )

    return assumption_id


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    with open(
        project_root / "config" / "economics.yaml",
        encoding="utf-8"
    ) as file:

        assumptions = yaml.safe_load(file)

    database_path = (
        project_root
        / "data"
        / "processed"
        / "digital_twin.duckdb"
    )

    with duckdb.connect(str(database_path)) as connection:

        assumption_id = create_financial_model(
            connection,
            assumptions
        )

        result = connection.execute(
            """
            SELECT
                scenario_id,
                revenue,
                standard_cogs,
                standard_gross_profit,
                standard_gross_margin_pct

            FROM analytics.financial_kpis

            WHERE assumption_id = ?

            ORDER BY scenario_id
            """,
            [assumption_id]
        ).df()

        print(result.to_string(index=False))