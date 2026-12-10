"""Command-line entry point. Sub-commands (ingest, build, score...) arrive in later phases."""

from nba_identity_lab import __version__


def main() -> None:
    print(f"NBA Identity Lab v{__version__}")


if __name__ == "__main__":
    main()
