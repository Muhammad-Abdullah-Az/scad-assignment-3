#!/usr/bin/env bash
# Runs all 10 Locust tests (restarting the app before each) and stores CSV + logs in results/.
set -u
cd "$(dirname "$0")"; mkdir -p results
run() {  # app  locustfile  variant  users  prefix  port
  uvicorn "$1:app" --port "$6" --log-level warning --timeout-keep-alive 30 & PID=$!
  sleep 2
  VARIANT=$3 locust -f "$2" --host "http://127.0.0.1:$6" --headless \
      -u "$4" -r 50 -t 30s --csv "results/$5" --only-summary \
      > "results/$5.log" 2>&1
  [ "$1" = booking_app ] && curl -s "http://127.0.0.1:$6/stats" > "results/$5_server_stats.json"
  kill $PID; wait $PID 2>/dev/null; sleep 1
}
for u in 100 200; do for v in v1 v2; do
  run booking_app booking_locustfile.py $v $u final_booking_${v}_$u 8001; done; done
for u in 50 100 200; do for v in poll sse; do
  run status_app status_locustfile.py $v $u final_status_${v}_$u 8002; done; done
