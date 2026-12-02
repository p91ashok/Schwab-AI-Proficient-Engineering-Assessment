"""Small demonstration CLI: python -m course_registration.cli"""
from .service import CourseOffering, CourseRegistrationService

def main():
    service = CourseRegistrationService(
        CourseOffering("COURSE-101", capacity=2, prerequisite_course_id="INTRO-100"),
        completed_courses={
            "learner-1": {"INTRO-100"},
            "learner-2": {"INTRO-100"},
            "learner-3": {"INTRO-100"},
            "learner-4": set(),
        },
    )
    for learner in ("learner-1", "learner-2", "learner-3", "learner-4"):
        print(service.enroll(learner))
    print("Drop:", service.drop("learner-1"))
    print("Final state:", service.snapshot())

if __name__ == "__main__":
    main()
