"""Entry point also works as a directly executed file in legacy local plugins."""
if __package__ in (None, ""):
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    __package__ = "fragment_links"

import argparse
import json
from .core import Store, DEFAULT_PORT, bridge_status
from .setup import load_settings, configure, prepare_launch
from .server import http_server, stdio


def main():
    parser = argparse.ArgumentParser(description="Experimental original-passage links for Codex desktop")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("mcp")
    commands.add_parser("doctor")
    startup = commands.add_parser('start-runtime')
    startup.add_argument('--wait', type=float, default=45)
    commands.add_parser('launch')
    serve = commands.add_parser("serve"); serve.add_argument("--port", type=int, default=DEFAULT_PORT)
    config = commands.add_parser('configure'); config.add_argument('--cdp-port-file', required=True); config.add_argument('--node')
    commands.add_parser('prepare-launch')
    args = parser.parse_args()
    load_settings()
    if args.command == "mcp":
        from .server import ensure_service
        try: ensure_service(Store())
        except (OSError, RuntimeError) as error:
            import sys
            print('Links runtime: '+str(error), file=sys.stderr)
        return stdio(Store())
    if args.command == "serve":
        from .lifecycle import run_server
        return run_server(args.port)
    if args.command in {'launch', 'start-runtime'}:
        from .startup import launch_desktop, start_runtime, record_startup
        try:
            result = launch_desktop() if args.command == 'launch' else start_runtime(args.wait)
        except (OSError, ValueError, RuntimeError) as error:
            result = {'status': 'startup_failed', 'reason': str(error)}
        record_startup(result)
        import sys
        if sys.stdout is not None: print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['status'] == 'runtime_started' else 1
    if args.command == "doctor":
        from .startup import doctor
        result = doctor()
    elif args.command == 'configure': result = configure(args.cdp_port_file, args.node)
    elif args.command == 'prepare-launch': result = prepare_launch()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
