from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from dida365 import (
    Dida365Client,
    Project,
    ProjectCreate,
    ProjectData,
    ProjectKind,
    ProjectUpdate,
    Task,
    TaskCreate,
    TaskPriority,
    TaskStatus,
    TaskUpdate,
    ServiceType,
    ViewMode,
)


DEFAULT_PROJECT_NAME = "杂项"


@dataclass
class ClientOptions:
    """Optional overrides when creating a Dida365Client.

    In most cases you can omit this and rely entirely on environment
    variables configured in ``.env``. These options are useful when you
    want to programmatically override specific fields.
    """

    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    service_type: Optional[ServiceType] = None
    redirect_uri: Optional[str] = None
    save_to_env: bool = True


async def get_client(
    options: Optional[ClientOptions] = None,
    *,
    ensure_authenticated: bool = True,
) -> Dida365Client:
    """Create a Dida365Client using .env and optional overrides.

    If ``ensure_authenticated`` is True and no token is present, this
    will automatically run the OAuth flow in the browser.
    """
    kwargs: dict = {}
    if options is not None:
        if options.client_id:
            kwargs["client_id"] = options.client_id
        if options.client_secret:
            kwargs["client_secret"] = options.client_secret
        if options.service_type:
            kwargs["service_type"] = options.service_type
        if options.redirect_uri:
            kwargs["redirect_uri"] = options.redirect_uri
        kwargs["save_to_env"] = options.save_to_env

    client = Dida365Client(**kwargs)

    if ensure_authenticated and not client.auth.token:
        await client.authenticate()

    return client


async def list_projects(
    options: Optional[ClientOptions] = None,
) -> List[Project]:
    """List all projects for the current account."""
    client = await get_client(options)
    return await client.get_projects()


async def get_project(
    project_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> Project:
    """Get a single project by ID."""
    client = await get_client(options)
    return await client.get_project(project_id=project_id)


async def get_project_by_name(
    name: str,
    *,
    options: Optional[ClientOptions] = None,
) -> Optional[Project]:
    """Find a project by its exact name.

    Returns the first project with a matching name, or ``None`` if no
    project is found.
    """
    projects = await list_projects(options)
    for project in projects:
        if project.name == name:
            return project
    return None


async def get_project_with_data(
    project_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> ProjectData:
    """Get a project together with its tasks and columns."""
    client = await get_client(options)
    return await client.get_project_with_data(project_id=project_id)


async def create_project(
    name: str,
    *,
    color: Optional[str] = None,
    view_mode: Optional[ViewMode] = None,
    kind: Optional[ProjectKind] = None,
    options: Optional[ClientOptions] = None,
) -> Project:
    """Create a new project."""
    client = await get_client(options)
    project = ProjectCreate(
        name=name,
        color=color,
        view_mode=view_mode or ViewMode.LIST,
        kind=kind or ProjectKind.TASK,
    )
    return await client.create_project(project)


async def update_project(
    project_id: str,
    *,
    name: Optional[str] = None,
    color: Optional[str] = None,
    view_mode: Optional[ViewMode] = None,
    kind: Optional[ProjectKind] = None,
    options: Optional[ClientOptions] = None,
) -> Project:
    """Update an existing project by ID."""
    client = await get_client(options)
    existing = await client.get_project(project_id=project_id)

    project = ProjectUpdate(
        id=existing.id,
        name=name if name is not None else existing.name,
        color=color if color is not None else existing.color,
        view_mode=view_mode if view_mode is not None else existing.view_mode,
        kind=kind if kind is not None else existing.kind,
        sort_order=existing.sort_order,
    )
    updated = await client.update_project(project)
    return updated


async def update_project_by_name(
    project_name: str,
    *,
    name: Optional[str] = None,
    color: Optional[str] = None,
    view_mode: Optional[ViewMode] = None,
    kind: Optional[ProjectKind] = None,
    options: Optional[ClientOptions] = None,
) -> Project:
    """Update a project by its current name."""
    project = await get_project_by_name(project_name, options=options)
    if project is None:
        raise ValueError(f"Project not found with name: {project_name}")
    return await update_project(
        project_id=project.id,
        name=name,
        color=color,
        view_mode=view_mode,
        kind=kind,
        options=options,
    )


async def delete_project(
    project_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> None:
    """Delete a project by ID."""
    client = await get_client(options)
    await client.delete_project(project_id=project_id)


async def delete_project_by_name(
    project_name: str,
    *,
    options: Optional[ClientOptions] = None,
) -> None:
    """Delete a project by name."""
    project = await get_project_by_name(project_name, options=options)
    if project is None:
        raise ValueError(f"Project not found with name: {project_name}")
    await delete_project(project_id=project.id, options=options)


async def list_tasks_in_project(
    project_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> List[Task]:
    """List all tasks within a given project."""
    client = await get_client(options)
    project_data = await client.get_project_with_data(project_id=project_id)
    return list(project_data.tasks)


async def get_task(
    project_id: str,
    task_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> Task:
    """Get a single task by project ID and task ID."""
    client = await get_client(options)
    return await client.get_task(project_id=project_id, task_id=task_id)


def _to_local_date(dt: Optional[datetime]) -> Optional[date]:
    """Convert a datetime to local date (or None)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone().date()


async def list_tasks_in_range(
    start: date,
    end: date,
    *,
    options: Optional[ClientOptions] = None,
    project_id: Optional[str] = None,
    include_completed: bool = False,
) -> List[Tuple[Project, Task]]:
    """List tasks whose start/due date falls within [start, end].

    If ``project_id`` is provided, only that project is scanned,
    otherwise all projects are scanned.
    """
    client = await get_client(options)

    projects: List[Project]
    if project_id:
        projects = [await client.get_project(project_id=project_id)]
    else:
        projects = await client.get_projects()

    results: List[Tuple[Project, Task]] = []

    for project in projects:
        data = await client.get_project_with_data(project_id=project.id)
        for task in data.tasks:
            if not include_completed and task.status == TaskStatus.COMPLETED:
                continue

            src = task.due_date or task.start_date
            d = _to_local_date(src)
            if d is None:
                continue

            if start <= d <= end:
                results.append((project, task))

    return results


async def list_tasks_for_date(
    target: date,
    *,
    options: Optional[ClientOptions] = None,
    project_id: Optional[str] = None,
    include_completed: bool = False,
) -> List[Tuple[Project, Task]]:
    """List tasks whose start/due date falls on the given day."""
    return await list_tasks_in_range(
        start=target,
        end=target,
        options=options,
        project_id=project_id,
        include_completed=include_completed,
    )


async def create_task_in_project(
    project_id: str,
    title: str,
    *,
    content: str = "",
    priority: TaskPriority = TaskPriority.NONE,
    start_date: Optional[datetime] = None,
    due_date: Optional[datetime] = None,
    is_all_day: Optional[bool] = None,
    options: Optional[ClientOptions] = None,
) -> Task:
    """Create a task in a project by project ID."""
    client = await get_client(options)
    task_model = TaskCreate(
        project_id=project_id,
        title=title,
        content=content or None,
        priority=priority,
        start_date=start_date,
        due_date=due_date,
        is_all_day=is_all_day,
    )
    return await client.create_task(task_model)


async def create_task_in_project_by_name(
    project_name: str,
    title: str,
    *,
    content: str = "",
    priority: TaskPriority = TaskPriority.NONE,
    start_date: Optional[datetime] = None,
    due_date: Optional[datetime] = None,
    is_all_day: Optional[bool] = None,
    options: Optional[ClientOptions] = None,
    ) -> Task:
    """Create a task in a project, locating the project by name."""
    project = await get_project_by_name(project_name, options=options)
    if project is None:
        raise ValueError(f"Project not found with name: {project_name}")

    return await create_task_in_project(
        project_id=project.id,
        title=title,
        content=content,
        priority=priority,
        start_date=start_date,
        due_date=due_date,
        is_all_day=is_all_day,
        options=options,
    )


async def create_task_default_project(
    title: str,
    *,
    content: str = "",
    priority: TaskPriority = TaskPriority.NONE,
    start_date: Optional[datetime] = None,
    due_date: Optional[datetime] = None,
    is_all_day: Optional[bool] = None,
    options: Optional[ClientOptions] = None,
) -> Task:
    """Create a task in the default project.

    Convention for agents:
    - If the caller does not explicitly specify a project,
      tasks should be placed in a project named ``杂项``.
    - If that project does not exist, this helper will create it.
    """
    client = await get_client(options)

    projects = await client.get_projects()
    project = next((p for p in projects if p.name == DEFAULT_PROJECT_NAME), None)
    if project is None:
        project = await client.create_project(ProjectCreate(name=DEFAULT_PROJECT_NAME))

    task_model = TaskCreate(
        project_id=project.id,
        title=title,
        content=content or None,
        priority=priority,
        start_date=start_date,
        due_date=due_date,
        is_all_day=is_all_day,
    )
    return await client.create_task(task_model)


async def complete_task_in_project(
    project_id: str,
    task_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> None:
    """Mark a task as completed by project ID and task ID."""
    client = await get_client(options)
    await client.complete_task(project_id=project_id, task_id=task_id)


async def complete_task_in_project_by_name(
    project_name: str,
    task_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> None:
    """Mark a task as completed by project name and task ID."""
    project = await get_project_by_name(project_name, options=options)
    if project is None:
        raise ValueError(f"Project not found with name: {project_name}")
    await complete_task_in_project(
        project_id=project.id,
        task_id=task_id,
        options=options,
    )


async def delete_task_in_project(
    project_id: str,
    task_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> None:
    """Delete a task by project ID and task ID."""
    client = await get_client(options)
    await client.delete_task(project_id=project_id, task_id=task_id)


async def delete_task_in_project_by_name(
    project_name: str,
    task_id: str,
    *,
    options: Optional[ClientOptions] = None,
) -> None:
    """Delete a task by project name and task ID."""
    project = await get_project_by_name(project_name, options=options)
    if project is None:
        raise ValueError(f"Project not found with name: {project_name}")
    await delete_task_in_project(
        project_id=project.id,
        task_id=task_id,
        options=options,
    )


async def update_task_in_project(
    project_id: str,
    task_id: str,
    *,
    title: Optional[str] = None,
    content: Optional[str] = None,
    priority: Optional[TaskPriority] = None,
     start_date: Optional[datetime] = None,
     due_date: Optional[datetime] = None,
     is_all_day: Optional[bool] = None,
    options: Optional[ClientOptions] = None,
) -> Task:
    """Update a task by project ID and task ID.

    Only the fields explicitly provided (title, content, priority,
    start_date, due_date, is_all_day) will be sent to the API, other
    fields保持不变。
    """
    client = await get_client(options)

    # Start from existing task state, then override provided fields.
    existing = await client.get_task(project_id=project_id, task_id=task_id)

    update = TaskUpdate(
        id=existing.id,
        project_id=existing.project_id,
        title=title if title is not None else existing.title,
        content=content if content is not None else existing.content,
        desc=existing.desc,
        is_all_day=is_all_day if is_all_day is not None else existing.is_all_day,
        start_date=start_date if start_date is not None else existing.start_date,
        due_date=due_date if due_date is not None else existing.due_date,
        time_zone=existing.time_zone,
        reminders=list(existing.reminders),
        repeat_flag=existing.repeat_flag,
        priority=priority if priority is not None else existing.priority,
        items=list(existing.items),
        sort_order=existing.sort_order,
    )

    updated = await client.update_task(update)
    if updated is None:
        updated = await client.get_task(project_id=project_id, task_id=task_id)
    return updated


async def update_task_in_project_by_name(
    project_name: str,
    task_id: str,
    *,
    title: Optional[str] = None,
    content: Optional[str] = None,
    priority: Optional[TaskPriority] = None,
     start_date: Optional[datetime] = None,
     due_date: Optional[datetime] = None,
     is_all_day: Optional[bool] = None,
    options: Optional[ClientOptions] = None,
) -> Task:
    """Update a task by project name and task ID."""
    project = await get_project_by_name(project_name, options=options)
    if project is None:
        raise ValueError(f"Project not found with name: {project_name}")
    return await update_task_in_project(
        project_id=project.id,
        task_id=task_id,
        title=title,
        content=content,
        priority=priority,
        start_date=start_date,
        due_date=due_date,
        is_all_day=is_all_day,
        options=options,
    )
