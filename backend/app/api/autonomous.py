import os
import threading
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import SessionLocal, get_db
from app.agents.autonomous_monitor_agent import AutonomousMonitorAgent

router = APIRouter(prefix="/autonomous", tags=["Autonomous System"])

_last_cycle = {"status": "not_started", "result": None}
_lock = threading.Lock()


def run_autonomous_cycle():
    global _last_cycle
    db = SessionLocal()
    try:
        result = AutonomousMonitorAgent(db).run_cycle()
        with _lock:
            _last_cycle = {"status": "completed", "result": result}
        return result
    except Exception as exc:
        with _lock:
            _last_cycle = {"status": "failed", "result": {"error": str(exc)}}
        raise
    finally:
        db.close()


@router.post("/run")
def run_now():
    return run_autonomous_cycle()


@router.get("/status")
def autonomous_status():
    interval = int(os.getenv("AUTONOMOUS_MONITOR_INTERVAL_SECONDS", "60"))
    with _lock:
        return {
            "enabled": True,
            "interval_seconds": interval,
            "last_cycle": _last_cycle,
        }


def start_background_monitor():
    interval = max(30, int(os.getenv("AUTONOMOUS_MONITOR_INTERVAL_SECONDS", "60")))

    def loop():
        # First scan happens shortly after backend startup.
        time.sleep(5)
        while True:
            try:
                run_autonomous_cycle()
            except Exception:
                pass
            time.sleep(interval)

    thread = threading.Thread(
        target=loop,
        name="autonomous-monitor",
        daemon=True,
    )
    thread.start()
