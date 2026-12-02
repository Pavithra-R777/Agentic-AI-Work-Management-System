import asyncio
import os
from app.database.database import SessionLocal
from app.agents.autonomous_monitor_agent import AutonomousMonitorAgent

INTERVAL_SECONDS=int(os.getenv("AUTONOMOUS_MONITOR_INTERVAL_SECONDS","300"))

async def autonomous_loop():
    while True:
        db=SessionLocal()
        try:
            AutonomousMonitorAgent(db).run_cycle()
        except Exception:
            db.rollback()
        finally:
            db.close()
        await asyncio.sleep(INTERVAL_SECONDS)
