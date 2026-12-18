import sys


def _utf8_console():
    """Windows console mặc định cp1252 -> in tiếng Việt bị lỗi; ép UTF-8 (bỏ qua nếu không có console)."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main():
    _utf8_console()
    if len(sys.argv) > 1 and sys.argv[1] in ("neon", "neon-cut", "news", "voice", "prep", "-h", "--help"):
        from .cli import main as cli
        cli()
    else:
        from .gui.app import run
        run()


if __name__ == "__main__":
    main()
