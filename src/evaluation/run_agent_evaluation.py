import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from time import sleep

from dotenv import load_dotenv

from src.agent.factory_agent import run_factory_agent

from src.evaluation.build_agent_benchmark import (
    validate_benchmark
)

from functools import partial

from src.agent.openrouter_gateway import OpenRouterGateway

INPUT_PRICE = 0.33
OUTPUT_PRICE = 0.71


def build_evaluation_prompt(case):

    if case["expected"] is None:

        return case["question"]

    field_names = ", ".join(
        case["expected"].keys()
    )

    return (
        case["question"]
        + "\n\n"
        + "Svara med endast ett JSON-objekt. "
        + "Objektet ska innehålla nyckeln answer, "
        + "som innehåller följande fält: "
        + field_names
        + ". Använd numeriska värden utan enheter, "
        + "eller null om värdet saknas. "
        + "Använd dessutom nyckeln explanation "
        + "för en kort motivering."
    )


def parse_structured_answer(text):

    text = text.strip()

    fenced = re.fullmatch(
        r"```(?:json)?\s*(.*?)\s*```",
        text,
        flags=re.DOTALL | re.IGNORECASE
    )

    if fenced:

        text = fenced.group(1)

    payload = json.loads(text)

    if not isinstance(payload, dict):

        raise ValueError("Invalid response object")

    answer = payload.get("answer")

    if not isinstance(answer, dict):

        raise ValueError("Missing answer object")

    return answer


def values_match(expected, actual, tolerance=0.0):

    if expected is None:

        return actual is None

    if isinstance(expected, bool):

        return (
            isinstance(actual, bool)
            and expected == actual
        )

    if isinstance(expected, (int, float)):

        if type(actual) not in (int, float):

            return False

        return (
            math.isfinite(actual)
            and math.isclose(
                actual,
                expected,
                rel_tol=0,
                abs_tol=tolerance
            )
        )

    if isinstance(expected, str):

        return (
            isinstance(actual, str)
            and actual.strip() == expected
        )

    return expected == actual


def compare_fields(case, actual):

    checks = []

    for field, expected in case["expected"].items():

        percentage_field = (
            field.endswith("_pct")
            or field.endswith("_pp")
            or (
                field == "difference"
                and "procent" in case["question"]
            )
        )

        tolerance = (
            0.02 if percentage_field else 0.0
        )

        present = field in actual

        actual_value = actual.get(field)

        correct = present and values_match(
            expected,
            actual_value,
            tolerance
        )

        checks.append({
            "field": field,
            "expected": expected,
            "actual": actual_value,
            "present": present,
            "correct": correct
        })

    return checks


def evaluate_case(
    case,
    database_path,
    agent_runner=run_factory_agent
):

    prompt = build_evaluation_prompt(case)

    try:

        result = agent_runner(
            prompt,
            database_path
        )

    except Exception as error:

        result = {
            "status": "error",
            "answer": (
                f"Agent execution failed: "
                f"{type(error).__name__}"
            ),
            "usage_complete": False,
            "trace": []
        }

    successful_tools = [
        item["tool"]
        for item in result.get("trace", [])
        if item["result"].get("status") == "success"
    ]

    preferred = case["preferred_tools"]

    preferred_tool_used = (
        any(
            tool in successful_tools
            for tool in preferred
        )
        if preferred else None
    )

    record = {
        "case_id": case["case_id"],
        "category": case["category"],
        "question": case["question"],
        "expected": case["expected"],
        "rubric": case["rubric"],
        "checks": [],
        "actual": None,
        "answer_correct": None,
        "successful_tools": successful_tools,
        "preferred_tool_used": preferred_tool_used,
        "agent_result": result
    }

    agent_status = result["status"]

    if agent_status == "error":

        if "rate limit" in result["answer"].lower():

            record["status"] = "rate_limited"

        else:

            record["status"] = "technical_error"

        return record

    if agent_status == "limited":

        record["status"] = "limited"

        return record

    if agent_status != "success":

        record["status"] = "technical_error"

        return record

    if case["expected"] is None:

        record["status"] = "review_pending"

        return record

    try:

        actual = parse_structured_answer(
            result["answer"]
        )

    except ValueError:

        record["status"] = "format_error"

        record["answer_correct"] = False

        return record

    checks = compare_fields(
        case,
        actual
    )

    correct = all(
        check["correct"]
        for check in checks
    )

    record["actual"] = actual

    record["checks"] = checks

    record["answer_correct"] = correct

    record["status"] = (
        "correct" if correct else "incorrect"
    )

    return record


def completed_case_ids(records):

    return {
        record["case_id"]
        for record in records
        if record["status"] != "rate_limited"
    }


def summarize_records(records):

    completed = [
        record for record in records
        if record["status"] != "rate_limited"
    ]

    structured = [
        record for record in completed
        if record["expected"] is not None
    ]

    correct = sum(
        record["status"] == "correct"
        for record in structured
    )

    correct_with_tools = sum(
        record["status"] == "correct"
        and bool(record["successful_tools"])
        for record in structured
    )

    count = len(structured)

    input_tokens = sum(
        record["agent_result"].get(
            "input_tokens", 0
        )
        for record in records
    )

    output_tokens = sum(
        record["agent_result"].get(
            "output_tokens", 0
        )
        for record in records
    )

    cost_usd = (
        input_tokens * INPUT_PRICE
        + output_tokens * OUTPUT_PRICE
    ) / 1_000_000

    return {
        "completed_cases": len(completed),
        "structured_cases": count,
        "correct_answers": correct,
        "accuracy_pct": (
            round(correct / count * 100, 2)
            if count else None
        ),
        "correct_with_successful_tools": (
            correct_with_tools
        ),
        "status_counts": dict(
            Counter(
                record["status"]
                for record in records
            )
        ),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": round(
            cost_usd, 6
        ),
        "usage_complete": all(
            record["agent_result"].get(
                "usage_complete", False
            )
            for record in records
        )
    }

def validate_holdout_benchmark(
    cases,
    manifest,
    benchmark_hash
):

    if not isinstance(cases, list) or len(cases) != 30:

        raise ValueError(
            "Holdout must contain exactly 30 cases"
        )

    if manifest.get("benchmark_sha256") != benchmark_hash:

        raise ValueError(
            "Holdout benchmark has changed"
        )

    if manifest.get("total_cases") != len(cases):

        raise ValueError(
            "Holdout manifest count mismatch"
        )

    questions = set()

    for index, case in enumerate(cases, start=1):

        if case["case_id"] != f"HO_{index:03d}":

            raise ValueError(
                "Invalid holdout case ID"
            )

        if case["question"] in questions:

            raise ValueError(
                "Duplicate holdout question"
            )

        questions.add(case["question"])

        if (
            not isinstance(case["expected"], dict)
            or not case["expected"]
            or case["rubric"] is not None
        ):

            raise ValueError(
                "Invalid holdout answer"
            )

def build_evaluation_runner(gateway_name):

    if gateway_name == "groq":

        return run_factory_agent

    if gateway_name == "openrouter":

        return partial(
            run_factory_agent,
            gateway=OpenRouterGateway()
        )

    raise ValueError("Unsupported API gateway")


def protocol_fingerprint(
    project_root,
    gateway_name="groq"
):

    digest = sha256()

    digest.update(
        gateway_name.encode("utf-8")
    )

    files = [

        Path(__file__),

        project_root / "src/agent/factory_agent.py",

        project_root / "src/agent/groq_gateway.py",

        project_root / "src/agent/tool_registry.py",

        project_root / "src/agent/factory_tools.py",

        project_root / "src/agent/factory_advanced_tools.py"
    ]

    if gateway_name == "openrouter":

        files.append(
            project_root / "src/agent/openrouter_gateway.py"
        )

    for path in files:

        digest.update(
            path.read_bytes()
        )

    return digest.hexdigest()


def file_fingerprint(path):

    digest = sha256()

    with path.open("rb") as file:

        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


def save_report(report, path):

    report["summary"] = summarize_records(
        report["records"]
    )

    report["updated_at_utc"] = datetime.now(
        timezone.utc
    ).isoformat()

    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(path)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-name",
        required=True
    )

    parser.add_argument(
        "--gateway",
        choices=["groq", "openrouter"],
        default="groq"
    )

    parser.add_argument(
        "--benchmark",
        choices=[
            "benchmark_v1",
            "holdout_v1"
        ],
        default="benchmark_v1"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=5
    )

    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=65
    )

    parser.add_argument(
        "--case-ids",
        nargs="+",
        default=None
    )

    args = parser.parse_args()

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        args.run_name
    ):

        raise ValueError("Invalid run name")

    if not 1 <= args.limit <= 100:

        raise ValueError("Invalid case limit")

    if not 0 <= args.delay_seconds <= 300:

        raise ValueError("Invalid delay")

    project_root = Path(
        __file__
    ).resolve().parents[2]

    load_dotenv(
        project_root / ".env"
    )

    factory_root = (
        project_root / "data" / "factory"
    )

    evaluation_root = (
        factory_root / "evaluation"
    )

    database_path = (
        factory_root / "factory_twin.duckdb"
    )

    benchmark_path = (
        evaluation_root / f"{args.benchmark}.json"
    )

    benchmark_bytes = benchmark_path.read_bytes()

    benchmark_hash = sha256(
        benchmark_bytes
    ).hexdigest()

    protocol_hash = protocol_fingerprint(
        project_root,
        args.gateway
    )

    database_hash = file_fingerprint(
        database_path
    )

    cases = json.loads(benchmark_bytes)

    if args.benchmark == "holdout_v1":

        manifest = json.loads(

            (
                evaluation_root
                / "holdout_manifest_v1.json"
            ).read_text(encoding="utf-8")
        )

        validate_holdout_benchmark(
            cases,
            manifest,
            benchmark_hash
        )

    else:

        validate_benchmark(cases)

    output_path = (
        evaluation_root
        / f"{args.run_name}.json"
    )

    metadata = {

        "benchmark_hash": benchmark_hash,

        "protocol_hash": protocol_hash,

        "database_hash": database_hash,

        "api_gateway": args.gateway,

        "provider": "Groq",

        "model": "openai/gpt-oss-120b",

        "price_per_million_input_usd": INPUT_PRICE,

        "price_per_million_output_usd": OUTPUT_PRICE,

        "price_basis": (
            "Estimated list price without "
            "cache discounts"
        ),

        "benchmark_name": args.benchmark,

        "benchmark_case_count": len(cases),
    }

    if output_path.exists():

        report = json.loads(
            output_path.read_text(
                encoding="utf-8"
            )
        )

        for key, value in metadata.items():

            if report.get(key) != value:

                raise ValueError(
                    f"Evaluation configuration changed: {key}. "
                    "Use a new run name."
                )

    else:

        report = {

            "run_name": args.run_name,

            **metadata,

            "records": []
        }

    completed = completed_case_ids(
        report["records"]
    )

    if args.case_ids:

        available_ids = {
            case["case_id"]
            for case in cases
        }

        if not set(args.case_ids) <= available_ids:

            raise ValueError("Unknown case ID")

    pending = [
        case for case in cases
        if case["case_id"] not in completed
        and (
            args.case_ids is None
            or case["case_id"] in args.case_ids
        )
    ][:args.limit]

    print(
        f"API gateway: {args.gateway}"
    )

    print("Provider: Groq")

    print("Model: openai/gpt-oss-120b")

    if pending:

        agent_runner = build_evaluation_runner(
            args.gateway
        )

    for index, case in enumerate(
        pending,
        start=1
    ):

        print(
            f"Running {index}/{len(pending)}: "
            f"{case['case_id']}",
            flush=True
        )

        record = evaluate_case(
            case,
            database_path,
            agent_runner=agent_runner
        )

        report["records"].append(record)

        save_report(
            report,
            output_path
        )

        print(
            f"Result: {record['status']}",
            flush=True
        )

        if record["status"] == "rate_limited":

            print(
                "Rate limit reached. "
                "Run the command again later to resume."
            )

            break

        if index < len(pending):

            sleep(args.delay_seconds)

    save_report(
        report,
        output_path
    )

    print("\nEvaluation summary:")

    print(
        json.dumps(
            report["summary"],
            indent=2
        )
    )

    print(f"\nReport: {output_path}")