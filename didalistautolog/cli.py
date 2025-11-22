from __future__ import annotations

import argparse
import asyncio
from datetime import date, datetime, timezone
from typing import Callable, Awaitable

from dida365 import TaskPriority

from .tools import (
    DEFAULT_PROJECT_NAME,
    complete_task_in_project,
    complete_task_in_project_by_name,
    create_task_default_project,
    create_task_in_project_by_name,
    delete_task_in_project,
    delete_task_in_project_by_name,
    get_project_by_name,
    list_projects,
    list_tasks_for_date,
    list_tasks_in_project,
    list_tasks_in_range,
    update_task_in_project,
    update_task_in_project_by_name,
)


AsyncCommand = Callable[[argparse.Namespace], Awaitable[None]]


def _to_local(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone()


def _format_task_time(task) -> str:
    start_local = _to_local(task.start_date)
    due_local = _to_local(task.due_date)

    if start_local and due_local:
        return (
            f"{start_local.strftime('%Y-%m-%d %H:%M')} -> "
            f"{due_local.strftime('%Y-%m-%d %H:%M')}"
        )
    if start_local:
        return start_local.strftime("%Y-%m-%d %H:%M")
    if due_local:
        return f"due {due_local.strftime('%Y-%m-%d %H:%M')}"
    return "-"


async def _cmd_list_projects(_args: argparse.Namespace) -> None:
    """List all projects."""
    projects = await list_projects()
    for project in projects:
        print(f"{project.id}\t{project.name}")


async def _cmd_list_tasks(args: argparse.Namespace) -> None:
    """List tasks in a given project."""
    if args.project_id:
        project_id = args.project_id
    else:
        project = await get_project_by_name(args.project)
        if project is None:
            print(f"Project not found with name: {args.project}")
            return
        project_id = project.id

    tasks = await list_tasks_in_project(project_id=project_id)
    for task in tasks:
        time_str = _format_task_time(task)
        print(f"{task.id}\t{time_str}\t{task.title}\tstatus={task.status}")


async def _cmd_list_tasks_by_date(args: argparse.Namespace) -> None:
    """List tasks for a specific date (optionally limited to one project)."""
    target = date.fromisoformat(args.date)

    project_id = None
    project_name = None
    if args.project_id:
        project_id = args.project_id
    elif args.project:
        project = await get_project_by_name(args.project)
        if project is None:
            print(f"Project not found with name: {args.project}")
            return
        project_id = project.id
        project_name = project.name

    pairs = await list_tasks_for_date(
        target,
        project_id=project_id,
        include_completed=args.include_completed,
    )

    if not pairs:
        print("No tasks found for the given date.")
        return

    last_project_id = None
    for project, task in pairs:
        if project.id != last_project_id:
            print(f"项目: {project.name} ({project.id})")
            last_project_id = project.id

        time_str = _format_task_time(task)
        # 打印任务ID、时间、标题、内容
        print(
            f"  - {task.id}\t{time_str}\t{task.title}\t{(task.content or '').strip()}"
        )


async def _cmd_list_tasks_in_range(args: argparse.Namespace) -> None:
    """List tasks whose date falls within [start_date, end_date]."""
    start = date.fromisoformat(args.start_date)
    end = date.fromisoformat(args.end_date)

    project_id = None
    if args.project_id:
        project_id = args.project_id
    elif args.project:
        project = await get_project_by_name(args.project)
        if project is None:
            print(f"Project not found with name: {args.project}")
            return
        project_id = project.id

    pairs = await list_tasks_in_range(
        start,
        end,
        project_id=project_id,
        include_completed=args.include_completed,
    )

    if not pairs:
        print("No tasks found in the given range.")
        return

    last_project_id = None
    for project, task in pairs:
        if project.id != last_project_id:
            print(f"项目: {project.name} ({project.id})")
            last_project_id = project.id

        time_str = _format_task_time(task)
        print(
            f"  - {task.id}\t{time_str}\t{task.title}\t{(task.content or '').strip()}"
        )


async def _cmd_create_task(args: argparse.Namespace) -> None:
    """Create a task in a project."""
    title: str = args.title
    content: str = args.content or ""
    priority_str: str = (args.priority or "").upper()

    priority = TaskPriority.NONE
    if priority_str:
        try:
            priority = TaskPriority[priority_str]
        except KeyError:
            valid = ", ".join(p.name for p in TaskPriority)
            raise SystemExit(f"Invalid priority '{args.priority}'. Valid values: {valid}")

    if args.project:
        task = await create_task_in_project_by_name(
            project_name=args.project,
            title=title,
            content=content,
            priority=priority,
        )
        print(f"Created task in project '{args.project}': {task.id}\t{task.title}")
    else:
        task = await create_task_default_project(
            title=title,
            content=content,
            priority=priority,
        )
        print(
            f"Created task in default project '{DEFAULT_PROJECT_NAME}': "
            f"{task.id}\t{task.title}"
        )


async def _cmd_complete_task(args: argparse.Namespace) -> None:
    """Mark a task as completed."""
    if args.project_id:
        project_id = args.project_id
        await complete_task_in_project(project_id=project_id, task_id=args.task_id)
        print(f"Completed task {args.task_id} in project {project_id}")
    else:
        await complete_task_in_project_by_name(
            project_name=args.project,
            task_id=args.task_id,
        )
        print(f"Completed task {args.task_id} in project '{args.project}'")


async def _cmd_delete_task(args: argparse.Namespace) -> None:
    """Delete a task."""
    if args.project_id:
        project_id = args.project_id
        await delete_task_in_project(project_id=project_id, task_id=args.task_id)
        print(f"Deleted task {args.task_id} from project {project_id}")
    else:
        await delete_task_in_project_by_name(
            project_name=args.project,
            task_id=args.task_id,
        )
        print(f"Deleted task {args.task_id} from project '{args.project}'")


async def _cmd_update_task(args: argparse.Namespace) -> None:
    """Update an existing task."""
    title = args.title
    content = args.content
    priority_str: str = (args.priority or "").upper()

    priority = None
    if priority_str:
        try:
            priority = TaskPriority[priority_str]
        except KeyError:
            valid = ", ".join(p.name for p in TaskPriority)
            raise SystemExit(f"Invalid priority '{args.priority}'. Valid values: {valid}")

    if title is None and content is None and priority is None:
        raise SystemExit("Nothing to update: provide at least one of --title, --content, --priority")

    if args.project_id:
        project_id = args.project_id
        task = await update_task_in_project(
            project_id=project_id,
            task_id=args.task_id,
            title=title,
            content=content,
            priority=priority,
        )
        print(f"Updated task {task.id} in project {project_id}: {task.title}")
    else:
        task = await update_task_in_project_by_name(
            project_name=args.project,
            task_id=args.task_id,
            title=title,
            content=content,
            priority=priority,
        )
        print(f"Updated task {task.id} in project '{args.project}': {task.title}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="didalistautolog.cli",
        description="Command line tools for interacting with Dida365/TickTick tasks.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # list-projects
    p_list_projects = subparsers.add_parser(
        "list-projects",
        help="List all projects.",
    )
    p_list_projects.set_defaults(func=_cmd_list_projects)

    # list-tasks
    p_list_tasks = subparsers.add_parser(
        "list-tasks",
        help="List tasks in a project.",
    )
    group = p_list_tasks.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--project",
        type=str,
        help="Project name to list tasks from.",
    )
    group.add_argument(
        "--project-id",
        type=str,
        help="Project ID to list tasks from.",
    )
    p_list_tasks.set_defaults(func=_cmd_list_tasks)

    # list-tasks-by-date
    p_list_tasks_by_date = subparsers.add_parser(
        "list-tasks-by-date",
        help="List tasks for a specific date (optionally filtered by project).",
    )
    p_list_tasks_by_date.add_argument(
        "--date",
        required=True,
        help="Target date in YYYY-MM-DD format.",
    )
    group_date = p_list_tasks_by_date.add_mutually_exclusive_group(required=False)
    group_date.add_argument(
        "--project",
        type=str,
        help="Project name to filter tasks.",
    )
    group_date.add_argument(
        "--project-id",
        type=str,
        help="Project ID to filter tasks.",
    )
    p_list_tasks_by_date.add_argument(
        "--include-completed",
        action="store_true",
        help="Include completed tasks as well.",
    )
    p_list_tasks_by_date.set_defaults(func=_cmd_list_tasks_by_date)

    # list-tasks-by-range
    p_list_tasks_range = subparsers.add_parser(
        "list-tasks-by-range",
        help=(
            "List tasks whose start/due date falls within the given "
            "date range [start_date, end_date]."
        ),
    )
    p_list_tasks_range.add_argument(
        "--start-date",
        required=True,
        help="Start date in YYYY-MM-DD format (inclusive).",
    )
    p_list_tasks_range.add_argument(
        "--end-date",
        required=True,
        help="End date in YYYY-MM-DD format (inclusive).",
    )
    group_range = p_list_tasks_range.add_mutually_exclusive_group(required=False)
    group_range.add_argument(
        "--project",
        type=str,
        help="Project name to filter tasks.",
    )
    group_range.add_argument(
        "--project-id",
        type=str,
        help="Project ID to filter tasks.",
    )
    p_list_tasks_range.add_argument(
        "--include-completed",
        action="store_true",
        help="Include completed tasks as well.",
    )
    p_list_tasks_range.set_defaults(func=_cmd_list_tasks_in_range)

    # create-task
    p_create_task = subparsers.add_parser(
        "create-task",
        help=(
            "Create a task. If --project is not provided, the task will be "
            f"created in the default project '{DEFAULT_PROJECT_NAME}'."
        ),
    )
    p_create_task.add_argument(
        "--title",
        required=True,
        help="Title of the task.",
    )
    p_create_task.add_argument(
        "--content",
        default="",
        help="Content/description of the task.",
    )
    p_create_task.add_argument(
        "--project",
        default=None,
        help="Project name. If omitted, the default project is used.",
    )
    p_create_task.add_argument(
        "--priority",
        default=None,
        help=(
            "Task priority. One of: "
            + ", ".join(p.name for p in TaskPriority)
        ),
    )
    p_create_task.set_defaults(func=_cmd_create_task)

    # complete-task
    p_complete_task = subparsers.add_parser(
        "complete-task",
        help="Mark a task as completed.",
    )
    group_complete = p_complete_task.add_mutually_exclusive_group(required=True)
    group_complete.add_argument(
        "--project",
        type=str,
        help="Project name that the task belongs to.",
    )
    group_complete.add_argument(
        "--project-id",
        type=str,
        help="Project ID that the task belongs to.",
    )
    p_complete_task.add_argument(
        "--task-id",
        required=True,
        help="ID of the task to complete.",
    )
    p_complete_task.set_defaults(func=_cmd_complete_task)

    # delete-task
    p_delete_task = subparsers.add_parser(
        "delete-task",
        help="Delete a task.",
    )
    group_delete = p_delete_task.add_mutually_exclusive_group(required=True)
    group_delete.add_argument(
        "--project",
        type=str,
        help="Project name that the task belongs to.",
    )
    group_delete.add_argument(
        "--project-id",
        type=str,
        help="Project ID that the task belongs to.",
    )
    p_delete_task.add_argument(
        "--task-id",
        required=True,
        help="ID of the task to delete.",
    )
    p_delete_task.set_defaults(func=_cmd_delete_task)

    # update-task
    p_update_task = subparsers.add_parser(
        "update-task",
        help="Update an existing task (title/content/priority).",
    )
    group_update = p_update_task.add_mutually_exclusive_group(required=True)
    group_update.add_argument(
        "--project",
        type=str,
        help="Project name that the task belongs to.",
    )
    group_update.add_argument(
        "--project-id",
        type=str,
        help="Project ID that the task belongs to.",
    )
    p_update_task.add_argument(
        "--task-id",
        required=True,
        help="ID of the task to update.",
    )
    p_update_task.add_argument(
        "--title",
        default=None,
        help="New title for the task.",
    )
    p_update_task.add_argument(
        "--content",
        default=None,
        help="New content/description for the task.",
    )
    p_update_task.add_argument(
        "--priority",
        default=None,
        help=(
            "New task priority. One of: "
            + ", ".join(p.name for p in TaskPriority)
        ),
    )
    p_update_task.set_defaults(func=_cmd_update_task)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)
    func: AsyncCommand = getattr(args, "func")
    asyncio.run(func(args))


if __name__ == "__main__":
    main()
