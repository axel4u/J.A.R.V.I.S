"""Manual recovery. Stop all JARVIS API workers before running."""
import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-workers-stopped", action="store_true")
    args = parser.parse_args()
    if not args.confirm_workers_stopped:
        parser.error("Stop all API workers and confirm before recovering plans.")
    from app.core.database import db
    count = db.recover_interrupted_plans()
    print(f"Marked {count} interrupted plan(s) failed. Review before retrying.")


if __name__ == "__main__":
    main()
