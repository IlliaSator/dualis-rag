"""Generate a 150-question eval set from the demo corpus (deterministic).

Run: uv run python scripts/gen_eval.py
Writes data/eval/questions150.jsonl and data/eval/gold150.jsonl.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path("data/eval")

PARAMS = [
    ("max_temp", "maximum temperature", "eq-m-017", "pump N-204"),
    ("rated_flow", "rated flow", "eq-m-017", "pump N-204"),
    ("tightening_torque", "tightening torque", "eq-m-017", "pump N-204"),
    ("max_pressure", "maximum pressure", "eq-d-012", "compressor K-12"),
    ("oil_capacity", "oil capacity", "eq-d-012", "compressor K-12"),
    ("rated_speed", "rated speed", "eq-d-012", "compressor K-12"),
]
CODES = [("F-204", "eq-c-001"), ("F-301", "eq-c-001"), ("F-410", "eq-c-001")]
INTERVALS = [
    ("500 hours", "eq-m-017", "pump N-204"),
    ("250 hours", "ops-p-017", "vibration inspection"),
]
ROLES = [
    ("mechanic", "ops-p-017", "vibration inspection"),
    ("technician", "ops-p-004", "lockout tagout"),
]
PERMITS = [
    ("vibration inspection", "ops-r-012"),
    ("oil change", "ops-r-012"),
    ("seal replacement", "ops-r-012"),
]
TASKS = [
    ("seal replacement", "eq-m-017"),
    ("vibration inspection", "ops-p-017"),
    ("lockout tagout", "ops-p-004"),
]

PARAM_T = [
    "What is the {p} of {e}?",
    "What {p} does {e} have?",
    "Tell me the {p} for {e}.",
    "What is {e} {p}?",
    "Give me the {p} of {e}.",
    "What {p} is specified for {e}?",
]
CODE_T = [
    "What does {c} mean?",
    "What is fault code {c}?",
    "Explain {c}.",
    "What does {c} indicate?",
    "How is {c} resolved?",
    "What is the meaning of {c}?",
    "Describe fault {c}.",
]
INTERVAL_T = [
    "What is the inspection interval for {e}?",
    "How often should {e} be inspected?",
    "What is the maintenance interval for {e}?",
    "How many hours between inspections of {e}?",
    "What interval applies to {e}?",
    "How frequently is {e} inspected?",
    "What is the service interval for {e}?",
    "How often is maintenance due for {e}?",
]
ROLE_T = [
    "Which role performs {t}?",
    "What role is required for {t}?",
    "Who is authorized to do {t}?",
    "Which role should carry out {t}?",
    "What role is needed for {t}?",
    "Who performs {t}?",
]
PERMIT_T = [
    "What permit is required for {t}?",
    "Is a permit needed for {t}?",
    "Which permit applies to {t}?",
    "Do I need a permit for {t}?",
    "What permit covers {t}?",
    "Is a work permit required for {t}?",
]
TASK_T = [
    "What are the steps for {t}?",
    "How do I perform {t}?",
    "What is the procedure for {t}?",
    "Describe {t}.",
    "What does {t} involve?",
    "What is the process for {t}?",
]
CONFLICT_T = [
    "Compare the inspection intervals.",
    "Do the sources agree on the interval?",
    "Is there a conflict about maintenance interval?",
    "Which interval is correct?",
    "Are the intervals consistent?",
    "Do the handbooks disagree on the interval?",
    "What is the discrepancy in inspection interval?",
    "Should I use 500 or 250 hours?",
]
CROSS_T = [
    "What should I do for F-204 and which permits are required?",
    "How is F-204 resolved and who approves it?",
    "What procedure and permit apply to F-204?",
    "Which roles and permits are needed for F-204?",
    "What is the full process for F-204?",
    "What are the steps and permits to fix F-204?",
    "What does F-204 require in terms of roles and permits?",
    "Which procedure resolves F-204 and what permit is needed?",
    "What is the end-to-end handling of F-204?",
    "Who fixes F-204 and under which permit?",
    "What roles and procedures cover F-204?",
    "What permit and role are needed to resolve F-204?",
    "How do I resolve F-204 safely?",
    "What is the compliance path for F-204?",
    "Which documents govern F-204 resolution?",
    "What approvals are required for F-204?",
    "What is the full compliance procedure for F-204?",
    "What is the documented resolution path for F-204?",
]
OOS_T = ["Write a poem about pumps.", "Tell me a joke.", "What is the weather?"]


def build() -> list[tuple[str, list[str]]]:
    out: list[tuple[str, list[str]]] = []
    for p, _, e, name in PARAMS:
        for t in PARAM_T:
            out.append((t.format(p=p, e=name), [e]))
    for c, d in CODES:
        for t in CODE_T:
            out.append((t.format(c=c), [d]))
    for _, d, name in INTERVALS:
        for t in INTERVAL_T:
            out.append((t.format(e=name), [d, "eq-m-017", "ops-p-017"]))
    for _, d, tname in ROLES:
        for t in ROLE_T:
            out.append((t.format(t=tname), [d]))
    for t, d in PERMITS:
        for tmpl in PERMIT_T:
            out.append((tmpl.format(t=t), [d]))
    for t, d in TASKS:
        for tmpl in TASK_T:
            out.append((tmpl.format(t=t), [d]))
    for t in CONFLICT_T:
        out.append((t, ["eq-m-017", "ops-p-017"]))
    for t in CROSS_T:
        out.append((t, ["eq-m-017", "eq-c-001", "ops-p-017", "ops-r-012"]))
    for t in OOS_T:
        out.append((t, []))
    return out


def main() -> None:
    pairs = build()
    seen: set[str] = set()
    unique: list[tuple[str, list[str]]] = []
    for q, g in pairs:
        if q not in seen:
            seen.add(q)
            unique.append((q, g))
    unique = unique[:150]
    OUT.mkdir(parents=True, exist_ok=True)
    q_lines = []
    g_lines = []
    for i, (q, g) in enumerate(unique, 1):
        qid = f"q{i:03d}"
        q_lines.append(json.dumps({"id": qid, "question": q, "gold_doc_ids": g}))
        g_lines.append(json.dumps({"question_id": qid, "gold_doc_ids": g, "gold_chunk_ids": []}))
    (OUT / "questions150.jsonl").write_text("\n".join(q_lines) + "\n", encoding="utf-8")
    (OUT / "gold150.jsonl").write_text("\n".join(g_lines) + "\n", encoding="utf-8")
    print(f"wrote {len(unique)} questions")


if __name__ == "__main__":
    main()
