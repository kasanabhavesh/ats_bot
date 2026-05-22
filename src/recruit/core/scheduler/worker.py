from __future__ import annotations

import logging
import signal
import sys
import time
from datetime import datetime, timezone

from recruit.config import Settings
from recruit.core.db.repository import Repository
from recruit.core.scheduler.cycle import CycleResult, append_worker_log, record_run, run_cycle

logger = logging.getLogger(__name__)


class WorkerController:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._stop_requested = False

    def request_stop(self, *_args) -> None:
        self._stop_requested = True
        logger.info("Stop requested — will exit after current cycle")

    def run_foreground(self) -> None:
        signal.signal(signal.SIGINT, self.request_stop)
        signal.signal(signal.SIGTERM, self.request_stop)

        repo = Repository(self.settings)
        repo.init_db()
        interval = self.settings.app.poll_interval_seconds

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
            ],
        )

        console = logging.getLogger("recruit.worker")
        console.info("Worker started (foreground). Press Ctrl+C to stop.")
        append_worker_log(self.settings, "Worker started (foreground)")

        while not self._stop_requested:
            started_at = datetime.now(timezone.utc).isoformat()
            run_id = repo.start_run()
            try:
                result = run_cycle(self.settings)
                record_run(self.settings, result, started_at, run_id)
                msg = (
                    f"Cycle done: +{result.jobs_discovered} discovered, "
                    f"{result.jobs_scored} scored, {result.jobs_tailored} tailored"
                )
                if result.errors:
                    msg += f" ({len(result.errors)} errors)"
                console.info(msg)
                append_worker_log(self.settings, msg)
            except Exception as e:
                fail = CycleResult(errors=[str(e)])
                record_run(self.settings, fail, started_at, run_id)
                console.error("Cycle failed: %s", e)
                append_worker_log(self.settings, f"Cycle failed: {e}")

            if self._stop_requested:
                break

            console.info("Sleeping %s seconds until next cycle...", interval)
            for _ in range(interval):
                if self._stop_requested:
                    break
                time.sleep(1)

        console.info("Worker stopped.")
        append_worker_log(self.settings, "Worker stopped")
