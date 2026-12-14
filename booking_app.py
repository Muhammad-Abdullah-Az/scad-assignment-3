"""LibSeat booking spike: inline confirmation (v1) vs queued confirmation (v2).

Run:  uvicorn booking_app:app --port 8001
"""
import queue
import threading
import time

from fastapi import FastAPI
from pydantic import BaseModel

CONFIRM_SECONDS = 0.3  # simulated cost of confirming a seat (DB write, checks)

app = FastAPI(title="LibSeat booking spike")


class BookingRequest(BaseModel):
    student_id: str
    seat_id: str


# --- deliberately tiny in-memory "database" (spike only, not durable) ---------
confirmed_seats: set[str] = set()
seat_lock = threading.Lock()
jobs: "queue.Queue[BookingRequest]" = queue.Queue()
counters = {"accepted": 0, "confirmed": 0}


def confirm(req: BookingRequest) -> bool:
    """Pretend to do the slow part of a booking; reject duplicate seats."""
    time.sleep(CONFIRM_SECONDS)
    with seat_lock:
        if req.seat_id in confirmed_seats:
            return False
        confirmed_seats.add(req.seat_id)
        counters["confirmed"] += 1
        return True


def worker_loop() -> None:
    """Single background worker used by the v2 variant."""
    while True:
        item = jobs.get()
        try:
            confirm(item)
        finally:
            jobs.task_done()


threading.Thread(target=worker_loop, daemon=True, name="confirm-worker").start()


@app.post("/v1/bookings")
def book_inline(req: BookingRequest):
    """Variant 1: the caller waits for the 300 ms confirmation."""
    ok = confirm(req)
    counters["accepted"] += 1
    return {"status": "confirmed" if ok else "rejected"}


@app.post("/v2/bookings")
def book_queued(req: BookingRequest):
    """Variant 2: enqueue and answer at once. 'received' is NOT a confirmed seat."""
    jobs.put(req)
    counters["accepted"] += 1
    return {"status": "received"}


@app.get("/stats")
def stats():
    """Used by the test protocol to see how large the v2 backlog got."""
    return {**counters, "backlog": jobs.qsize()}


@app.post("/reset")
def reset():
    with seat_lock:
        confirmed_seats.clear()
        counters.update(accepted=0, confirmed=0)
    with jobs.mutex:
        jobs.queue.clear()
    return {"status": "reset"}
