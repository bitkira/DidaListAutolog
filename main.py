import asyncio

from didalistautolog.tools import list_projects


async def main_async() -> None:
    """Example entrypoint using the high-level tools.

    This script will:
    1. 初始化客户端（自动读取 .env，并在需要时完成 OAuth 授权）
    2. 列出当前账号下所有项目
    """
    print("正在获取项目列表...")
    projects = await list_projects()

    if not projects:
        print("当前账号下没有项目。")
        return

    print("项目列表：")
    for project in projects:
        print(f"- {project.name} ({project.id})")


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
