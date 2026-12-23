import logging
import threading

from src.orchestration.run_tracker import update_heartbeat

logger = logging.getLogger("finpulse.orchestration")


class HeartbeatManager:
    def __init__(self, run_id, interval_seconds=60):
        self.run_id = run_id
        self.interval_seconds = interval_seconds
        self.stop_event = threading.Event()
        self.thread = None

    def _heartbeat_loop(self):
        while not self.stop_event.wait(self.interval_seconds):
            try:
                update_heartbeat(self.run_id)
                logger.debug(
                    "Heartbeat updated for run %s",
                    self.run_id,
                )
            except Exception:
                logger.exception(
                    "Heartbeat update failed for run %s",
                    self.run_id,
                )

    def start(self):
        if self.thread is not None:
            return

        self.thread = threading.Thread(
            target=self._heartbeat_loop,
            name=f"heartbeat-{self.run_id}",
            daemon=True,
        )
        self.thread.start()

        logger.info("Heartbeat manager started for run %s", self.run_id)

    def stop(self):
        if self.thread is None:
            return

        self.stop_event.set()
        self.thread.join(timeout=self.interval_seconds + 5)
        self.thread = None

        logger.info("Heartbeat manager stopped for run %s", self.run_id)