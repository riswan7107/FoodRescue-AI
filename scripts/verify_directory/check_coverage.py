"""Quick CLI check to print live FoodRescue AI 38-district directory coverage."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.database.session import SessionLocal
from app.models.all_models import DistrictDirectoryCoverage


def main():
    db = SessionLocal()
    try:
        rows = db.query(DistrictDirectoryCoverage).order_by(DistrictDirectoryCoverage.district.asc()).all()
        print(f"Total TN Districts: {len(rows)}")
        covered = sum(1 for r in rows if r.total_discovered > 0)
        print(f"Districts with >=1 listed organisation: {covered} / {len(rows)}")
        print("-" * 72)
        print(f"{'District':<20} {'Listed':>6} {'Verified':>8} {'Phone':>6} {'Level':<10}")
        print("-" * 72)
        for r in rows:
            print(f"{r.district:<20} {r.total_discovered:>6} {r.verified_count:>8} {r.confirmed_phone_count:>6} {r.coverage_level:<10}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
