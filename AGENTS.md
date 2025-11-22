## DidaListAutolog

基于官方开放接口封装的一个小工具，使用第三方库 [`dida365`](https://pypi.org/project/dida365/)
对 Dida365 / TickTick 进行自动化操作（创建任务、管理项目等）。

对 Agent 来说，你只需要知道：

- 不要关心 OAuth 和环境配置，已由宿主提前准备好；
- 只通过 `didalistautolog.tools` 暴露的函数读写任务和项目。

> 注意：本项目和 Dida365 / TickTick 官方无关，只是对其开放接口的封装与示例。

---

## Agent 使用约定

作为使用方（Agent），请遵循：

- 不修改 `.env`、`pyproject.toml` 等配置文件；
- 不直接调用底层库 `dida365`，而是优先使用 `didalistautolog.tools`；
- 所有调用都在异步上下文中执行（使用 `asyncio.run` 或已有的事件循环）。
- 当用户在自然语言里没有明确指定任务所属项目时，默认将任务创建到名为「杂项」的项目中（如不存在则按约定自动创建）。
- 当用户只给出「任务 + 一个时间点」时，将该时间点视为开始时间，默认设置一个持续 45 分钟的时间段：`due = start + 45min`，`is_all_day = False`；当用户给出开始时间和结束时间时，则严格按给定的起止时间设置 `start_date` / `due_date`，`is_all_day = False`。
- 当需要创建或更新**全天任务**时，设置 `is_all_day = True`，并让 `start_date` 与 `due_date` 使用同一个时间点（单点时间戳即可，用于标识日期）；不要手动构造 `00:00 -> 23:59` 或跨日的时间区间来表示全天。

## 封装工具：`didalistautolog.tools`

这一模块是在 `dida365` 客户端之上的一层薄封装，主要目的是：

- 根据 `.env` 自动初始化 `Dida365Client`；
- 在需要时自动完成 OAuth 授权；
- 提供简单的「列项目 / 列任务 / 按项目创建任务」等高频操作。

### 工具列表（只需使用这些）

模块：`didalistautolog.tools`

- `list_projects(options: ClientOptions | None = None) -> List[Project]`  
  列出当前账号下的所有项目。
- `get_project(project_id: str, *, options: ClientOptions | None = None) -> Project`  
  按 ID 获取单个项目。
- `get_project_by_name(name: str, *, options: ClientOptions | None = None) -> Optional[Project]`  
  按名称精确查找项目；找不到则返回 `None`。
- `get_project_with_data(project_id: str, *, options: ClientOptions | None = None) -> ProjectData`  
  获取项目及其所有任务、列信息。
- `create_project(name: str, *, color: Optional[str] = None, view_mode: Optional[ViewMode] = None, kind: Optional[ProjectKind] = None, options: ClientOptions | None = None) -> Project`  
  创建一个新项目。
- `update_project(project_id: str, *, name: Optional[str] = None, color: Optional[str] = None, view_mode: Optional[ViewMode] = None, kind: Optional[ProjectKind] = None, options: ClientOptions | None = None) -> Project`  
  按 ID 更新项目名称 / 颜色 / 视图模式 / 类型。
- `delete_project(project_id: str, *, options: ClientOptions | None = None) -> None`  
  按 ID 删除项目。
- `list_tasks_in_project(project_id: str, *, options: ClientOptions | None = None) -> List[Task]`  
  获取指定项目中的所有任务。
- `get_task(project_id: str, task_id: str, *, options: ClientOptions | None = None) -> Task`  
  按项目 ID + 任务 ID 获取单个任务。
- `create_task_in_project(project_id: str, title: str, *, content: str = "", priority: TaskPriority = TaskPriority.NONE, start_date: Optional[datetime] = None, due_date: Optional[datetime] = None, is_all_day: Optional[bool] = None, options: ClientOptions | None = None) -> Task`  
  在指定项目 ID 下创建任务，可选设置开始/截止时间和是否为全天任务。
- `create_task_in_project_by_name(project_name: str, title: str, *, content: str = "", priority: TaskPriority = TaskPriority.NONE, start_date: Optional[datetime] = None, due_date: Optional[datetime] = None, is_all_day: Optional[bool] = None, options: ClientOptions | None = None) -> Task`  
  通过项目名称定位项目并创建任务，可选设置时间。
- `create_task_default_project(title: str, *, content: str = "", priority: TaskPriority = TaskPriority.NONE, start_date: Optional[datetime] = None, due_date: Optional[datetime] = None, is_all_day: Optional[bool] = None, options: ClientOptions | None = None) -> Task`  
  在**默认项目**中创建任务：如果调用方没有指定项目，约定统一使用名称为「杂项」的项目；若项目不存在，会自动创建后再写入任务，同样支持可选时间字段。
- `complete_task_in_project(project_id: str, task_id: str, *, options: ClientOptions | None = None) -> None`  
  按项目 ID 和任务 ID 将任务标记为完成。
- `delete_task_in_project(project_id: str, task_id: str, *, options: ClientOptions | None = None) -> None`  
  按项目 ID 和任务 ID 删除任务。
- `update_task_in_project(project_id: str, task_id: str, *, title: Optional[str] = None, content: Optional[str] = None, priority: Optional[TaskPriority] = None, start_date: Optional[datetime] = None, due_date: Optional[datetime] = None, is_all_day: Optional[bool] = None, options: ClientOptions | None = None) -> Task`  
  按项目 ID 和任务 ID 更新任务标题 / 内容 / 优先级 / 时间（未传的字段保持不变）。
- `list_tasks_for_date(target: date, *, options: ClientOptions | None = None, project_id: Optional[str] = None, include_completed: bool = False) -> List[Tuple[Project, Task]]`  
  按「某一天」列出所有任务（根据开始/截止日期判断）。
- `list_tasks_in_range(start: date, end: date, *, options: ClientOptions | None = None, project_id: Optional[str] = None, include_completed: bool = False) -> List[Tuple[Project, Task]]`  
  按日期区间列出所有任务（可用于按周查询）。
- `get_client(options: ClientOptions | None = None, *, ensure_authenticated: bool = True) -> Dida365Client`  
  （可选）如果需要更底层的能力，可用此函数获取原始 `Dida365Client`。

其中 `ClientOptions` 是可选参数：当你确实需要覆盖默认行为（例如关闭写回 `.env`）时才使用。否则，直接忽略即可。

---
