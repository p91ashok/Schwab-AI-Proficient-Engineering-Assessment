import threading
from course_registration import CourseOffering, CourseRegistrationService


def make_service(capacity=2, completed=None):
    return CourseRegistrationService(
        CourseOffering("CS-201", capacity, "CS-101"),
        completed or {f"L{i}": {"CS-101"} for i in range(1, 10)},
    )


def test_enroll_when_capacity_available():
    svc = make_service()
    assert svc.enroll("L1").status == "enrolled"
    assert svc.snapshot()["available_seats"] == 1
    assert svc.check_invariants()


def test_full_course_adds_eligible_learner_to_waitlist():
    svc = make_service(capacity=1)
    svc.enroll("L1")
    assert svc.enroll("L2").status == "waitlisted"
    assert svc.snapshot()["waitlisted"] == ["L2"]


def test_duplicate_enrollment_and_waitlist_requests_do_not_duplicate():
    svc = make_service(capacity=1)
    assert svc.enroll("L1").status == "enrolled"
    assert svc.enroll("L1").status == "already_enrolled"
    svc.enroll("L2")
    assert svc.enroll("L2").status == "already_waitlisted"
    state = svc.snapshot()
    assert state["enrolled"] == ["L1"]
    assert state["waitlisted"] == ["L2"]


def test_drop_promotes_fifo_candidate():
    svc = make_service(capacity=1)
    svc.enroll("L1")
    svc.enroll("L2")
    svc.enroll("L3")
    result = svc.drop("L1")
    assert result.status == "dropped"
    assert result.promoted_learner_id == "L2"
    assert svc.snapshot()["enrolled"] == ["L2"]
    assert svc.snapshot()["waitlisted"] == ["L3"]


def test_ineligible_learner_is_not_enrolled_or_waitlisted():
    svc = make_service(capacity=0, completed={"bad": set()})
    assert svc.enroll("bad").status == "prerequisite_failed"
    assert svc.snapshot()["enrolled"] == []
    assert svc.snapshot()["waitlisted"] == []


def test_ineligible_front_is_retained_and_next_eligible_is_promoted():
    completed = {"L1": {"CS-101"}, "bad": set(), "good": {"CS-101"}}
    svc = make_service(capacity=1, completed=completed)
    svc.enroll("L1")
    # Both learners join while eligible; then the authoritative prerequisite
    # record changes before the seat opens.
    svc.update_completed_courses("bad", {"CS-101"})
    svc.enroll("bad")
    svc.enroll("good")
    svc.update_completed_courses("bad", set())
    result = svc.drop("L1")
    assert result.promoted_learner_id == "good"
    assert svc.snapshot()["waitlisted"] == ["bad"]
    assert svc.snapshot()["enrolled"] == ["good"]


def test_invalid_and_repeated_drops_are_clear_and_state_safe():
    svc = make_service()
    before = svc.snapshot()
    assert svc.drop("").status == "invalid_request"
    assert svc.drop("missing").status == "not_enrolled"
    assert svc.snapshot() == before
    svc.enroll("L1")
    assert svc.drop("L1").status == "dropped"
    after_first_drop = svc.snapshot()
    assert svc.drop("L1").status == "not_enrolled"
    assert svc.snapshot() == after_first_drop


def test_invalid_enrollment_request_does_not_mutate_state():
    svc = make_service()
    before = svc.snapshot()
    assert svc.enroll("   ").status == "invalid_request"
    assert svc.snapshot() == before


def test_zero_capacity_waitlists_eligible_learner():
    svc = make_service(capacity=0)
    assert svc.enroll("L1").status == "waitlisted"
    assert svc.snapshot()["available_seats"] == 0


def test_concurrent_enrollment_never_exceeds_capacity_or_duplicates():
    svc = make_service(capacity=3)
    barrier = threading.Barrier(9)
    results = []
    result_lock = threading.Lock()

    def worker(i):
        barrier.wait()
        result = svc.enroll(f"L{i}")
        with result_lock:
            results.append(result)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(1, 10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    state = svc.snapshot()
    assert len(state["enrolled"]) == 3
    assert len(state["waitlisted"]) == 6
    assert len({r.learner_id for r in results}) == 9
    assert svc.check_invariants()
