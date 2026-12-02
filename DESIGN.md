# Design Specification

## Scope and service boundary
The service manages exactly one `CourseOffering`. Its public operations are `enroll(learner_id)`, `drop(learner_id)`, and `snapshot()`. It does not own learner identity, course catalog, grades, or prerequisite completion; prerequisite facts are supplied at construction as a mapping of learner IDs to completed course IDs and can be refreshed through `update_completed_courses()`.

## Data/API design
- `CourseOffering`: `course_id`, non-negative `capacity`, optional `prerequisite_course_id`.
- Internal state: ordered `enrolled` list and ordered `waitlisted` list.
- `EnrollmentResult`: status, human-readable message, learner ID.
- `DropResult`: status, message, learner ID, optional promoted learner ID.
- `snapshot()` returns defensive copies and available seat count.

Statuses include `enrolled`, `waitlisted`, `already_enrolled`, `already_waitlisted`, `prerequisite_failed`, `invalid_request`, `dropped`, and `not_enrolled`.

## Assumptions and policy
1. A learner is eligible when no prerequisite is configured, or their completed-course set contains the configured prerequisite course ID.
2. Ineligible enrollment requests are rejected and are not put on the waitlist.
3. Eligibility may change after a learner has joined the waitlist (for example, prerequisite facts can be refreshed by a future integration). At promotion time, the service scans from the queue head and promotes the first currently eligible learner.
4. Ineligible waitlisted learners are skipped for that promotion but retained in their existing relative FIFO order. They may become eligible before a later seat opens.
5. Duplicate requests for an enrolled or waitlisted learner return a duplicate status without mutating state. A learner cannot be both enrolled and waitlisted.
6. A drop is valid only for a currently enrolled learner. Repeated or unknown drops return `not_enrolled` and do not change state.

## Invariants
- `0 <= len(enrolled) <= capacity`.
- No duplicate learner IDs in either collection.
- Enrolled and waitlisted sets are disjoint.
- Each successful drop removes exactly one enrolled learner, then promotes at most one waitlisted learner.
- A promotion fills the available seat, so occupancy never exceeds capacity.

## Concurrency and persistence
All reads and state transitions use one `threading.RLock`. Enrollment, dropping, promotion, and snapshots are atomic relative to other service calls in this process. This is appropriate for the in-memory fallback. It is not a cross-process or distributed lock and does not provide durable persistence. A database implementation would need a transaction/row lock or equivalent serialization around capacity check + insert and drop + queue promotion; a unique constraint on `(offering_id, learner_id)` would additionally protect against duplicates.

## Tradeoffs
Ordered Python lists make FIFO behavior straightforward and auditable for a small queue. Promotion is O(n). For large queues, use a persistent ordered queue with indexed eligibility checks while preserving the documented skip-and-retain policy.
