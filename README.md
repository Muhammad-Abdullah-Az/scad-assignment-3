# SCAD Assignment 3 - code
Muhammad Abdullah Azam (SP24-BSE-034)

Files: booking_app.py, booking_locustfile.py (Q3) | status_app.py, status_locustfile.py (Q4)
Setup: pip install -r requirements.txt
Run everything: ./run_tests.sh   (writes CSV + logs into results/)
Manual: uvicorn booking_app:app --port 8001 --timeout-keep-alive 30
        VARIANT=v2 locust -f booking_locustfile.py --host http://127.0.0.1:8001 -u 100 -r 50 -t 30s
