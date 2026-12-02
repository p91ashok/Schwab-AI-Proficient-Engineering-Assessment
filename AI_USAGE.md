# AI Prompt and Use Record

## Engineering activity
AI was used in this assessment response to decompose the requested feature, propose a minimal service design, draft the implementation and tests, and prepare the design/setup/use documentation. The output was reviewed and adjusted before packaging.

## Actual prompts in this interaction
1. **Assessment specification:** the user supplied the full “Focused AI-Assisted Engineering Assessment: Course Waitlist” problem statement, acceptance criteria, scope boundaries, deliverables, and candidate expectations.
   - AI contribution: distilled the scope to one offering; identified enrollment, drop, FIFO promotion, prerequisite policy, invariants, tests, concurrency, and documentation requirements.
   - Decision: accepted the bounded scope and used an in-memory Python service with no frontend or database.
   - Files/decisions informed: all project files.

2. **Implementation request:** “Use the minimal Python service fallback and prepare all assessment deliverables.”
   - AI contribution: generated the Python service, CLI example, pytest suite, design specification, README, limitations, and this use record.
   - Decision: implementation draft accepted after review, with edits described below.
   - Files informed: `course_registration/service.py`, `course_registration/cli.py`, `tests/test_service.py`, `DESIGN.md`, `README.md`, `LIMITATIONS.md`.

## Review decisions and edits
- **Accepted:** a single-offering service boundary, explicit prerequisite check, duplicate protection, FIFO promotion, defensive snapshots, and one process-local lock around state transitions.
- **Accepted with a policy choice:** ineligible learners at promotion time are skipped for that seat but retained in their relative queue order. New ineligible requests are rejected rather than waitlisted. This is documented in code and `DESIGN.md`.
- **Edited:** added `update_completed_courses()` so eligibility can be refreshed from an authoritative source and the “ineligible at queue head” case can be tested through the public API rather than mutating private service state.
- **Edited:** tests were aligned to the actual public result statuses and API.
- **Not implemented:** database persistence, distributed locking, frontend, authentication, notifications, or multi-course rules; these are outside the specified scope.

## Independent verification
- Ran `python -m pytest -q`; result: **10 passed**.
- Tests cover available capacity, full capacity, duplicate enrolled/waitlisted requests, FIFO promotion, prerequisite rejection, retained-but-skipped ineligible queue entries, invalid enrollment, invalid/repeated drops, zero capacity, and concurrent enrollment.
- Concurrency test submits nine simultaneous requests against capacity three and checks exactly three enrolled, six waitlisted, and preserved invariants.
- Reviewed the service to confirm `enroll`, `drop` plus promotion, prerequisite refresh, and `snapshot` are serialized by the same `RLock`.
- `TEST_RESULTS.txt` contains the command and captured test output.

## Candor
The interaction did not include a separate series of prompt/response experiments. This record lists the actual task prompt and implementation request, and summarizes the AI contribution in this interaction rather than inventing additional prompts or verbatim AI excerpts. No supplied starter repository or `Course-Registration-Rubric-Score.md` was available; this is the documented minimal Python fallback.
