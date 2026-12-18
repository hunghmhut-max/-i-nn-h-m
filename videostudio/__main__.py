import sys


def main():
    if len(sys.argv) > 1 and sys.argv[1] in ("neon", "neon-cut", "news", "voice", "prep", "-h", "--help"):
        from .cli import main as cli
        cli()
    else:
        from .gui.app import run
        run()


if __name__ == "__main__":
    main()
