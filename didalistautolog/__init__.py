"""High-level tools for automating Dida365/TickTick with dida365 client.

This package provides thin convenience wrappers around the upstream
``dida365`` library, focusing on:

- Simple client initialisation based on ``.env``
- Auto OAuth authentication on first use
- Easy helpers to list projects and create tasks
"""

from .tools import (  # noqa: F401
    ClientOptions,
    create_task_default_project,
    create_task_in_project,
    create_task_in_project_by_name,
    complete_task_in_project,
    complete_task_in_project_by_name,
    delete_task_in_project,
    delete_task_in_project_by_name,
    list_tasks_for_date,
    list_tasks_in_range,
    get_client,
    get_project_by_name,
    list_projects,
    list_tasks_in_project,
    # new exports
    get_task,
    get_project,
    get_project_with_data,
    create_project,
    update_project,
    update_project_by_name,
    delete_project,
    delete_project_by_name,
)

__all__ = [
    "ClientOptions",
    "create_task_default_project",
    "create_task_in_project",
    "create_task_in_project_by_name",
    "complete_task_in_project",
    "complete_task_in_project_by_name",
    "delete_task_in_project",
    "delete_task_in_project_by_name",
    "list_tasks_for_date",
    "list_tasks_in_range",
    "get_client",
    "get_project_by_name",
    "list_projects",
    "list_tasks_in_project",
    "get_task",
    "get_project",
    "get_project_with_data",
    "create_project",
    "update_project",
    "update_project_by_name",
    "delete_project",
    "delete_project_by_name",
]
