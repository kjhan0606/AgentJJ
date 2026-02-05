"""Entry point for AgentJJ."""

import sys
import argparse


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="AgentJJ - Gemini + Claude-code TUI")
    parser.add_argument(
        "--classic",
        action="store_true",
        help="Use classic mode (single request-response)"
    )
    parser.add_argument(
        "--v2",
        action="store_true",
        help="Use v2 goal-based autonomous mode (default)"
    )
    args = parser.parse_args()

    try:
        from .config import get_config
        config = get_config()

        if args.classic:
            # Classic single request-response mode
            from .app import AgentJJApp
            app = AgentJJApp(config)
        else:
            # v2 Goal-based autonomous mode (default)
            from .app_v2 import AgentJJV2App
            app = AgentJJV2App(config)

        app.run()
    except ValueError as e:
        print(f"설정 오류: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n종료합니다.")
        sys.exit(0)


if __name__ == "__main__":
    main()
