import argparse
import json
import sys

from twilio.rest import Client

from .analyze import analyze_call
from .config import ASSESSMENT_NUMBER, Settings
from .scenarios import SCENARIOS, SCENARIOS_BY_ID
from .storage import CallStore


def place_calls(settings: Settings, scenario_ids: list[str], execute: bool) -> None:
    if execute and len(scenario_ids) > settings.max_calls_per_run:
        raise SystemExit(f"Refusing {len(scenario_ids)} calls; limit is {settings.max_calls_per_run}")
    unknown = set(scenario_ids) - SCENARIOS_BY_ID.keys()
    if unknown:
        raise SystemExit(f"Unknown scenarios: {', '.join(sorted(unknown))}")
    plan = {"to": ASSESSMENT_NUMBER, "from": settings.twilio_from_number, "scenarios": scenario_ids}
    print(json.dumps(plan, indent=2))
    if not execute:
        print("Dry run only. Add --execute to place calls.")
        return
    settings.require_runtime_secrets()
    client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    for scenario_id in scenario_ids:
        call = client.calls.create(
            to=ASSESSMENT_NUMBER,
            from_=settings.twilio_from_number,
            url=f"{settings.public_base_url}/twiml?scenario={scenario_id}",
            method="POST",
            timeout=30,
            time_limit=settings.max_call_seconds,
            record=True,
            recording_channels="dual",
            recording_status_callback=f"{settings.public_base_url}/callbacks/recording",
            recording_status_callback_event=["completed"],
            status_callback=f"{settings.public_base_url}/callbacks/call",
            status_callback_event=["initiated", "answered", "completed"],
        )
        print(f"{scenario_id}: {call.sid}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Athena patient voice bot")
    sub = parser.add_subparsers(dest="command", required=True)
    call = sub.add_parser("call")
    selection = call.add_mutually_exclusive_group()
    selection.add_argument("--scenario", action="append", choices=SCENARIOS_BY_ID)
    selection.add_argument(
        "--baseline", action="store_true", help="Select the ten baseline challenge scenarios"
    )
    selection.add_argument("--all", action="store_true", help="Preview every configured scenario")
    call.add_argument("--execute", action="store_true", help="Actually incur telephony/API charges")
    analyze = sub.add_parser("analyze")
    analyze.add_argument("call_sid")
    args = parser.parse_args()
    settings = Settings()
    if args.command == "call":
        if args.baseline:
            ids = [s.id for s in SCENARIOS[:10]]
        elif args.all:
            ids = [s.id for s in SCENARIOS]
        else:
            ids = args.scenario or []
        if not ids:
            parser.error("choose --scenario ID or --all")
        place_calls(settings, ids, args.execute)
    elif args.command == "analyze":
        result = analyze_call(settings, CallStore(settings.calls_dir), args.call_sid)
        print(json.dumps(result, indent=2))
    else:
        sys.exit(2)


if __name__ == "__main__":
    main()
