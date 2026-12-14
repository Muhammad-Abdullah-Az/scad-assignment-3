"""CampusEats order-status spike: /status (polling) vs /stream (SSE).
Run:  uvicorn status_app:app --port 8002
"""
import asyncio
import json
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

STAGES = ["received", "cooking", "ready"]
CYCLE = 10.0  # seconds between status changes of one order
# order -> [stage index, time of last change]; changes are staggered across orders
orders = {i: [0, time.time()] for i in range(1, 51)}
changed = asyncio.Event()


async def simulator():
    await asyncio.sleep(1)
    while True:
        for oid, st in orders.items():
            st[0] = (st[0] + 1) % len(STAGES)
            st[1] = time.time()
            changed.set(); changed.clear()      # wake every SSE listener
            await asyncio.sleep(CYCLE / len(orders))  # stagger: one order each 0.2 s


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(simulator())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)


def view(oid):
    stage, ts = orders[oid]
    return {"order": oid, "status": STAGES[stage], "changed_at": ts}


@app.get("/status")
async def status(order: int = 1):
    return view(order)


@app.get("/stream")
async def stream(order: int = 1):
    async def events():
        last = None
        while True:
            cur = view(order)
            if cur["changed_at"] != last:
                last = cur["changed_at"]
                yield f"data: {json.dumps(cur)}\n\n"
            await changed.wait()
    return StreamingResponse(events(), media_type="text/event-stream")
