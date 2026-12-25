"""Fill the database with INVENTED demo data (no real people).

Usage:
    python seed.py           # seed only if the database is empty
    python seed.py --reset   # wipe all rows, then seed
"""
import sys

from app.demo_seed import STAFF_EMAIL, STAFF_PASSWORD, STUDENT_PASSWORD, seed_demo_data

if __name__ == "__main__":
    if seed_demo_data(reset="--reset" in sys.argv):
        print("Seeded demo data (all invented).")
        print(f"  Staff login:   {STAFF_EMAIL} / {STAFF_PASSWORD}")
        print(f"  Student login: maya.thompson@example.com / {STUDENT_PASSWORD}")
    else:
        print("Database already has data; use --reset to rebuild it.")
