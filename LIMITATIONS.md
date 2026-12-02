# Limitations and Follow-up Risks

- **Volatile state:** all enrollment and waitlist data is lost when the process exits.
- **Single-process locking:** `RLock` protects threads in one process only; multiple service instances or hosts can race without transactional persistence.
- **Prerequisite freshness:** completed-course data is a constructor-time snapshot. A production integration should define how prerequisite changes are refreshed and synchronized.
- **Waitlist policy:** skipped ineligible learners remain queued indefinitely unless they become eligible or an explicit administrative policy removes them. This is intentional and documented.
- **No cancellation reason, audit log, notifications, or authorization:** excluded from the bounded scope.
- **Queue scalability:** list scanning is O(n); suitable for a small demonstration, not a high-volume registration system.
- **No cross-offering constraints:** learner conflicts, term limits, and multi-course rules are out of scope.
