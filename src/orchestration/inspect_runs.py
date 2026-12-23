from src.orchestration.run_tracker import (
    get_recent_runs,
    get_run_tasks,
)


def display_run(run):
    print("\n" + "=" * 65)
    print(f"Run ID:   {run['run_id']}")
    print(f"Pipeline: {run['pipeline_name']}")
    print(f"Status:   {run['status']}")
    print(f"Started:  {run['started_at']}")
    print(f"Duration: {run['duration_seconds']} seconds")

    if run.get("error"):
        print(f"Error:    {run['error']}")

    tasks = get_run_tasks(run["run_id"])

    print("\nTasks:")

    if not tasks:
        print("  No tasks recorded.")
        return

    for task in tasks:
        print(
            f"  {task['task_name']:<20}"
            f"{task['status']:<15}"
            f"{task['duration_seconds']} seconds"
        )

        if task.get("error"):
            print(f"    Error: {task['error']}")

def display_summary(runs):
    total = len(runs)

    successful = sum(
        run["status"] == "success" for run in runs
    )
    partial = sum(
        run["status"] == "partial_success" for run in runs
    )
    failed = sum(
        run["status"] == "failed" for run in runs
    )
    running = sum(
        run["status"] == "running" for run in runs
    )

    completed = [
        run for run in runs
        if run["status"] in ("success", "partial_success", "failed")
    ]

    durations = [
        run["duration_seconds"]
        for run in completed
        if run["duration_seconds"] is not None
    ]

    average_duration = (
        sum(durations) / len(durations)
        if durations else 0
    )

    success_rate = (
        successful / len(completed) * 100
        if completed else 0
    )

    print("\nFINPULSE ORCHESTRATION SUMMARY")
    print("-" * 45)
    print(f"Total runs:          {total}")
    print(f"Successful:          {successful}")
    print(f"Partial success:     {partial}")
    print(f"Failed:              {failed}")
    print(f"Still running:       {running}")
    print(f"Success rate:        {success_rate:.1f}%")
    print(f"Average duration:    {average_duration:.2f} seconds")

def main():
    runs = get_recent_runs(limit=10)
    display_summary(runs)

    print("\nFINPULSE PIPELINE RUN HISTORY")
    print(f"Showing {len(runs)} recent runs.")

    if not runs:
        print("No pipeline runs found.")
        return

    for run in runs:
        display_run(run)

    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()