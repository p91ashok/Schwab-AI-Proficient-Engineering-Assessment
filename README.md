# Course Registration — bounded service slice

A minimal Python implementation of one course offering's enrollment, drop, and FIFO waitlist promotion. It uses an in-memory store and a process-local lock; no frontend, database, deployment, identity provider, or external integrations are included.

## Requirements
- Python 3.10+
- pytest (development/test dependency)

## Setup and run

From this directory:

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python -m pytest -q
python -m course_registration.cli
```

## Service API

```python
from course_registration import CourseOffering, CourseRegistrationService

service = CourseRegistrationService(
    CourseOffering("CS-201", capacity=2, prerequisite_course_id="CS-101"),
    completed_courses={"learner-1": {"CS-101"}},
)
result = service.enroll("learner-1")
service.update_completed_courses("learner-1", {"CS-101"})  # refresh prerequisite facts
drop_result = service.drop("learner-1")
state = service.snapshot()
```

`enroll()` returns an `EnrollmentResult`; `drop()` returns a `DropResult`. Result `status` values are stable machine-readable outcomes. `snapshot()` returns copies of the current state.

See [DESIGN.md](DESIGN.md), [AI_USAGE.md](AI_USAGE.md), and [LIMITATIONS.md](LIMITATIONS.md).
