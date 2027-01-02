"""RAG quality regression check against a running agent.

Runs a fixed question set through POST /api/query and asserts expectations
per case: source counts, whether a rewrite happened, answer substrings.

    python -m app.eval --workspace <uuid> [--questions eval/questions.json]
                       [--agent-url http://127.0.0.1:8000] [--token dev-secret]

Question file format (JSON list):
    {
      "question": "회의록에서 결정된 일정은?",
      "history": [],
      "expect": {
        "min_sources": 1,
        "rewritten": false,
        "answer_contains": []
      }
    }

Exit code is non-zero when any case fails.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx

DEFAULT_QUESTIONS = Path(__file__).resolve().parent.parent / "eval" / "questions.json"


def evaluate_case(expect: dict, response: dict) -> list[str]:
    """Return a list of expectation failures; empty means the case passed."""
    failures: list[str] = []
    sources = response.get("sources") or []
    answer = response.get("answer") or ""
    rewritten = response.get("rewritten_query") is not None

    if "min_sources" in expect and len(sources) < expect["min_sources"]:
        failures.append(
            f"sources {len(sources)} < min_sources {expect['min_sources']}"
        )
    if "max_sources" in expect and len(sources) > expect["max_sources"]:
        failures.append(
            f"sources {len(sources)} > max_sources {expect['max_sources']}"
        )
    if "rewritten" in expect and rewritten != expect["rewritten"]:
        failures.append(
            f"rewritten={rewritten} != expected {expect['rewritten']}"
        )
    for needle in expect.get("answer_contains", []):
        if needle not in answer:
            failures.append(f'answer does not contain "{needle}"')
    return failures


async def run_case(
    client: httpx.AsyncClient, workspace_id: str, case: dict
) -> dict:
    resp = await client.post(
        "/api/query",
        json={
            "workspace_id": workspace_id,
            "question": case["question"],
            "history": case.get("history", []),
        },
    )
    resp.raise_for_status()
    return resp.json()


async def run_eval(args: argparse.Namespace) -> int:
    cases = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    headers = {"Authorization": f"Bearer {args.token}"}
    failed = 0

    async with httpx.AsyncClient(
        base_url=args.agent_url, headers=headers, timeout=180
    ) as client:
        for i, case in enumerate(cases, 1):
            name = case.get("name") or f"case {i}"
            try:
                result = await run_case(client, args.workspace, case)
            except httpx.HTTPError as e:
                print(f"[FAIL] {name}: request failed: {e}")
                failed += 1
                continue

            failures = evaluate_case(case.get("expect", {}), result)
            if failures:
                failed += 1
                print(f"[FAIL] {name}: {case['question']}")
                for f in failures:
                    print(f"       - {f}")
            else:
                n = len(result.get("sources") or [])
                print(f"[PASS] {name}: sources={n}")

    print(f"\n{len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="RAG quality eval runner")
    parser.add_argument("--workspace", required=True, help="workspace UUID")
    parser.add_argument("--questions", default=str(DEFAULT_QUESTIONS))
    parser.add_argument("--agent-url", default="http://127.0.0.1:8000")
    parser.add_argument("--token", default="dev-secret")
    args = parser.parse_args()

    if not Path(args.questions).is_file():
        print(f"questions file not found: {args.questions}", file=sys.stderr)
        return 2
    return asyncio.run(run_eval(args))


if __name__ == "__main__":
    sys.exit(main())
