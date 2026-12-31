"""Score PolicyPine on the questions in questions.json.

python -m evals.run --search-only            Test only the search. Uses no AI requests.
python -m evals.run --name baseline          Full test. Saves evals/results/baseline.json.
python -m evals.run --name v2 --compare baseline
"""
import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from sqlalchemy import select

from app.answers import answer_question
from app.config import settings
from app.database import SessionLocal
from app.llm import LLMError
from app.models import Document, Role
from app.permissions import visible_levels
from app.search import search
from evals.scoring import find_problem

HERE = Path(__file__).parent
RESULTS = HERE / "results"


def page_name(match) -> str:
    return f"{match.title}, page {match.page}"


def check_documents(db, cases) -> None:
    uploaded = set(db.scalars(select(Document.title)))
    needed = {page.rsplit(",", 1)[0] for case in cases for page in case.get("pages", [])}
    if needed - uploaded:
        raise SystemExit(f"Upload these first: {', '.join(sorted(needed - uploaded))}")


def test_search(db, cases) -> None:
    """Is the right page in the top 5? Does anything restricted get through?"""
    levels = dict(db.execute(select(Document.id, Document.minimum_role)).all())
    hits = total = leaks = 0
    for case in cases:
        role = Role(case["role"])
        matches = search(db, role, case["question"])
        leaks += sum(levels[m.document_id] not in visible_levels(role) for m in matches)
        if "pages" in case:
            total += 1
            missing = set(case["pages"]) - {page_name(m) for m in matches}
            hits += not missing
            if missing:
                print(f"  Not in top 5: #{case['id']} {case['question']} {sorted(missing)}")
    print(f"Search found the right page: {hits} of {total} ({hits / total:.0%})")
    print(f"Restricted passages returned: {leaks}")


def ask(db, case):
    """Ask one question, waiting if we go over the free per-minute limit."""
    for attempt in range(3):
        try:
            return answer_question(db, Role(case["role"]), case["question"])
        except LLMError as error:
            if attempt == 2:
                raise
            print(f"  {error} Waiting 60 seconds...")
            time.sleep(60)


def test_answers(db, cases, name: str, pause: float) -> dict:
    path = RESULTS / f"{name}.json"
    done = json.loads(path.read_text()) if path.exists() else {}
    if done:
        print(f"Continuing '{name}', {len(done)} already done. For a new test, use a new name.")
    RESULTS.mkdir(exist_ok=True)
    for case in cases:
        if str(case["id"]) in done:
            continue
        try:
            answer = ask(db, case)
        except LLMError as error:
            print(f"Stopped: {error} Run the same command later to continue.")
            break
        cited = [page_name(source) for source in answer.sources]
        problem = find_problem(case, answer.found, answer.text, cited)
        done[str(case["id"])] = {
            "kind": case["kind"], "question": case["question"], "answer": answer.text,
            "cited": cited, "problem": problem, "model": settings.groq_model,
        }
        path.write_text(json.dumps(done, indent=2, ensure_ascii=False) + "\n")
        print(f"{'FAIL' if problem else 'pass'}  #{case['id']} {case['question']}")
        if problem:
            print(f"      {problem}\n      Answer: {answer.text}")
        time.sleep(pause)
    return done


def report(results: dict, total: int) -> None:
    kinds = defaultdict(list)
    for result in results.values():
        kinds[result["kind"]].append(result["problem"] is None)
    print()
    for kind, passed in kinds.items():
        print(f"{kind:<12}{sum(passed)} of {len(passed)}")
    passed = sum(sum(group) for group in kinds.values())
    if len(results) == total:
        print(f"ACCURACY    {passed} of {total} ({passed / total:.0%})")
    else:
        print(f"Not finished: {len(results)} of {total} questions done, {passed} passed.")


def compare(old: dict, new: dict) -> None:
    for number in new.keys() & old.keys():
        before, after = old[number]["problem"], new[number]["problem"]
        if (before is None) != (after is None):
            print(f"{'Broken' if after else 'Fixed'}: #{number} {new[number]['question']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--search-only", action="store_true")
    parser.add_argument("--name", default="baseline")
    parser.add_argument("--compare", metavar="NAME")
    parser.add_argument("--pause", type=float, default=10, help="seconds between questions")
    args = parser.parse_args()

    cases = json.loads((HERE / "questions.json").read_text())
    with SessionLocal() as db:
        check_documents(db, cases)
        test_search(db, cases)
        if args.search_only:
            return
        results = test_answers(db, cases, args.name, args.pause)
    report(results, len(cases))
    if args.compare:
        compare(json.loads((RESULTS / f"{args.compare}.json").read_text()), results)


if __name__ == "__main__":
    main()
