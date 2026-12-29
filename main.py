from __future__ import annotations

if __name__ == "__main__":
    import argparse
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(description="泡泡 · 离线屏幕翻译")
    parser.add_argument("--demo", type=Path, help="只处理指定图片，不截屏")
    parser.add_argument(
        "--check", action="store_true", help="在隔离的虚拟画面中进行离线自检，成功返回 0"
    )
    args = parser.parse_args()
    if args.check:
        import os

        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from paopao.selfcheck import run

        sys.exit(run())
    from paopao.app import main

    sys.exit(main(args.demo))
