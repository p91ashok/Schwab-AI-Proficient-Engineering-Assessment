"""Thread-safe in-memory enrollment, drop, and FIFO waitlist service.

Policy:
- A learner must have completed the offering's prerequisite course, if one is set.
- Ineligible enrollment requests are rejected; they are not added to the waitlist.
- During promotion, scan the queue from the front and promote the first currently
  eligible learner. Ineligible learners remain in the queue, in their relative order.
- A learner may be enrolled or waitlisted at most once.
"""
from dataclasses import dataclass, field
from threading import RLock
from typing import Optional


@dataclass(frozen=True)
class CourseOffering:
    course_id: str
    capacity: int
    prerequisite_course_id: Optional[str] = None

    def __post_init__(self):
        if not self.course_id.strip():
            raise ValueError("course_id must not be empty")
        if self.capacity < 0:
            raise ValueError("capacity must be zero or greater")


@dataclass(frozen=True)
class EnrollmentResult:
    status: str
    message: str
    learner_id: str


@dataclass(frozen=True)
class DropResult:
    status: str
    message: str
    learner_id: str
    promoted_learner_id: Optional[str] = None


@dataclass
class _State:
    enrolled: list[str] = field(default_factory=list)
    waitlisted: list[str] = field(default_factory=list)


class CourseRegistrationService:
    """One-offering service. All state transitions are protected by one lock."""

    def __init__(self, offering: CourseOffering, completed_courses=None):
        self.offering = offering
        self._completed_courses = {
            learner: set(courses)
            for learner, courses in (completed_courses or {}).items()
        }
        self._state = _State()
        self._lock = RLock()

    def _valid_learner_id(self, learner_id: str) -> bool:
        return isinstance(learner_id, str) and bool(learner_id.strip())

    def _eligible(self, learner_id: str) -> bool:
        prerequisite = self.offering.prerequisite_course_id
        return prerequisite is None or prerequisite in self._completed_courses.get(learner_id, set())

    def update_completed_courses(self, learner_id: str, completed_courses) -> None:
        """Refresh one learner's prerequisite facts from the authoritative source."""
        if not self._valid_learner_id(learner_id):
            raise ValueError("learner_id must be a non-empty string")
        with self._lock:
            self._completed_courses[learner_id] = set(completed_courses)

    def enroll(self, learner_id: str) -> EnrollmentResult:
        with self._lock:
            if not self._valid_learner_id(learner_id):
                return EnrollmentResult("invalid_request", "learner_id must be a non-empty string", str(learner_id))
            if learner_id in self._state.enrolled:
                return EnrollmentResult("already_enrolled", "Learner is already enrolled", learner_id)
            if learner_id in self._state.waitlisted:
                return EnrollmentResult("already_waitlisted", "Learner is already on the waitlist", learner_id)
            if not self._eligible(learner_id):
                return EnrollmentResult("prerequisite_failed", "Required prerequisite has not been completed", learner_id)
            if len(self._state.enrolled) < self.offering.capacity:
                self._state.enrolled.append(learner_id)
                return EnrollmentResult("enrolled", "Enrollment successful", learner_id)
            self._state.waitlisted.append(learner_id)
            return EnrollmentResult("waitlisted", "Course is full; learner added to waitlist", learner_id)

    def drop(self, learner_id: str) -> DropResult:
        with self._lock:
            if not self._valid_learner_id(learner_id):
                return DropResult("invalid_request", "learner_id must be a non-empty string", str(learner_id))
            if learner_id not in self._state.enrolled:
                return DropResult("not_enrolled", "Learner is not currently enrolled", learner_id)

            self._state.enrolled.remove(learner_id)
            promoted = self._promote_one()
            return DropResult(
                "dropped",
                "Enrollment dropped" if promoted is None else f"Enrollment dropped; promoted {promoted}",
                learner_id,
                promoted,
            )

    def _promote_one(self) -> Optional[str]:
        # Iterate in FIFO order. Remove only the first eligible candidate.
        for index, learner_id in enumerate(self._state.waitlisted):
            if self._eligible(learner_id):
                self._state.waitlisted.pop(index)
                self._state.enrolled.append(learner_id)
                return learner_id
        return None

    def snapshot(self) -> dict:
        """Return a defensive, consistent snapshot suitable for tests/API output."""
        with self._lock:
            return {
                "course_id": self.offering.course_id,
                "capacity": self.offering.capacity,
                "enrolled": list(self._state.enrolled),
                "waitlisted": list(self._state.waitlisted),
                "available_seats": self.offering.capacity - len(self._state.enrolled),
            }

    def check_invariants(self) -> bool:
        with self._lock:
            enrolled = self._state.enrolled
            waitlisted = self._state.waitlisted
            return (
                len(enrolled) <= self.offering.capacity
                and len(enrolled) == len(set(enrolled))
                and len(waitlisted) == len(set(waitlisted))
                and not (set(enrolled) & set(waitlisted))
            )
