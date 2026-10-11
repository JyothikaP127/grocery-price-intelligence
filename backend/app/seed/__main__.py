import argparse

from app.seed.seed import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the Grocery Price Intelligence Platform database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Wipe existing seed-managed tables before reseeding (safe to re-run).",
    )
    args = parser.parse_args()
    run(reset=args.reset)


if __name__ == "__main__":
    main()
