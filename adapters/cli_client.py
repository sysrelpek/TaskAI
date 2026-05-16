import argparse
import sys
import json
import uuid
import getpass
from datetime import datetime, timedelta
from multiprocessing.connection import Client
from ports.config_loader import ApplicationConfigurationService
from ports.ipc_config import get_ipc_address

if __name__ == "__main__":
    ApplicationConfigurationService.load_environment_variables("config.env")
    parser = argparse.ArgumentParser(description="Hexagonal Scheduler CLI")
    parser.add_argument("--name", "-n", required=True)
    parser.add_argument("--delay", "-d", type=int, default=5)
    parser.add_argument("--payload", "-p", default="{}")
    args = parser.parse_args()

    corr_id = f"TR-CLI-{uuid.uuid4().hex[:8].upper()}"
    run_at = datetime.now() + timedelta(seconds=args.delay)
    
    try: p_load = json.loads(args.payload)
    except: p_load = {"meta": args.payload}

    packet = {
        "name": args.name, "run_at": run_at.isoformat(), "payload": p_load,
        "triggered_by_user": getpass.getuser(), "correlation_id": corr_id, "dependencies": p_load.get("dependencies", [])
    }
    try:
        with Client(get_ipc_address()) as conn:
            conn.send(json.dumps(packet))
            if conn.recv() == "SUCCESS":
                print(f"[OK] Task '{args.name}' scheduled! Trace: {corr_id}")
    except:
        print("[ERROR] Failed to reach scheduler daemon socket pipe.")
        sys.exit(1)
