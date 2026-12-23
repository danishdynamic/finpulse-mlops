
import logging


from src.orchestration.run_tracker import (
    start_task,
    finish_task,
    fail_task,
    interrupt_task,
    update_heartbeat,
)

logger = logging.getLogger("finpulse.orchestration")

def execute_task(run_id, task_name, function, *args, **kwargs):
    logger.info("Starting task: %s", task_name)

    update_heartbeat(run_id)
    task = start_task(run_id, task_name)

    try:
        result = function(*args, **kwargs)

        finish_task(task)
        update_heartbeat(run_id)

        logger.info("Completed task: %s", task_name)

        return result

    except KeyboardInterrupt:
        interrupt_task(task, "Task interrupted by user.")
        update_heartbeat(run_id)

        logger.warning("Task interrupted: %s", task_name)
        raise

    except Exception as exc:
        fail_task(task, exc)
        update_heartbeat(run_id)

        logger.exception("Task failed: %s", task_name)
        raise
