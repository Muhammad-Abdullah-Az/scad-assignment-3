"""Locust workload for status_app.py.  Choose the variant with VARIANT=poll|sse.

Each simulated user "views" one order until it has seen two status changes.
Staleness = time the client noticed a change - time the server made it.
It is reported as a custom OBS row so it appears in the Locust CSV.

locust -f status_locustfile.py --host http://127.0.0.1:8002 --headless \
       -u 50 -r 50 -t 30s --csv results/final_status_poll_50
"""
import json
import os
import random
import time

from locust import HttpUser, between, events, task

VARIANT = os.environ.get("VARIANT", "poll")
POLL_EVERY = 2.0
CHANGES_TO_WATCH = 2


def observe(user, changed_at):
    """Record how stale this observation was (milliseconds)."""
    staleness_ms = max(0.0, (time.time() - changed_at) * 1000)
    events.request.fire(request_type="OBS", name=f"staleness {VARIANT}",
                        response_time=staleness_ms, response_length=0,
                        exception=None, context={})


class Viewer(HttpUser):
    wait_time = between(1, 3)

    @task
    def view_order(self):
        order = random.randint(1, 50)
        if VARIANT == "poll":
            self.poll(order)
        else:
            self.listen(order)

    def poll(self, order):
        seen, last = 0, None
        while seen < CHANGES_TO_WATCH:
            data = self.client.get("/status", params={"order": order},
                                   name="GET /status").json()
            if last is not None and data["changed_at"] != last:
                observe(self, data["changed_at"])
                seen += 1
            last = data["changed_at"]
            time.sleep(POLL_EVERY)

    def listen(self, order):
        seen = -1  # first event is the current state, not a change
        with self.client.get("/stream", params={"order": order}, stream=True,
                             name="GET /stream", catch_response=True) as resp:
            for line in resp.iter_lines():
                if not line.startswith(b"data:"):
                    continue
                data = json.loads(line[5:])
                seen += 1
                if seen > 0:
                    observe(self, data["changed_at"])
                if seen >= CHANGES_TO_WATCH:
                    break
            resp.success()
