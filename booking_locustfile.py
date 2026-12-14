"""Locust workload for booking_app.py.  Choose the variant with VARIANT=v1|v2.

locust -f booking_locustfile.py --host http://127.0.0.1:8001 --headless \
       -u 100 -r 50 -t 30s --csv results/final_booking_v1_100
"""
import itertools
import os

from locust import HttpUser, between, task

VARIANT = os.environ.get("VARIANT", "v1")
_ids = itertools.count(1)  # shared counter -> every student and seat is unique


class Student(HttpUser):
    wait_time = between(2, 5)  # realistic think time

    def on_start(self):
        self.student_id = f"student-{next(_ids)}"

    @task
    def book_seat(self):
        seat = f"seat-{next(_ids)}"  # unique seat: measures latency, not conflicts
        self.client.post(
            f"/{VARIANT}/bookings",
            json={"student_id": self.student_id, "seat_id": seat},
            name=f"POST /{VARIANT}/bookings",
        )
