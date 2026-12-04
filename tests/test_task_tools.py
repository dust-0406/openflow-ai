from app.tools import task_tools
import pytest
import json

def test_create_task(monkeypatch):
    def fake_add_task(title):
        return {
            "id": 1,
            "title": title,
            "done": False,
        }

    monkeypatch.setattr(
        task_tools.database,
        "add_task",
        fake_add_task,
    )

    result = task_tools.create_task("Learn Python")

    assert result["id"] == 1
    assert result["title"] == "Learn Python"
    assert result["done"] is False


def test_create_task_rejects_empty_title():
    with pytest.raises(
        ValueError,
        match="任务标题不能为空"
    ):
        task_tools.create_task("")


def test_create_task_rejects_whitespace_title():
    with pytest.raises(
        ValueError,
        match="任务标题不能为空"
    ):
        task_tools.create_task("   ")

def test_create_task_rejects_title_over_200_characters():
    title = "a" * 201

    with pytest.raises(
        ValueError,
        match="任务标题不能超过200个字符"
    ):
        task_tools.create_task(title)


def test_create_task_strips_title_whitespace(monkeypatch):
    received_title = {}

    def fake_add_task(title):
        received_title["title"] = title
        return {
            "id": 1,
            "title": title,
            "done": False,
        }

    monkeypatch.setattr(
        task_tools.database,
        "add_task",
        fake_add_task,
    )

    task_tools.create_task("  Learn Python  ")

    assert received_title["title"] == "Learn Python"


def test_list_tasks(monkeypatch):
    fake_tasks = [
        {
            "id": 1,
            "title": "Learn Python",
            "done": False,
        },
        {
            "id": 2,
            "title": "Build OpenFlow AI",
            "done": True,
        },
    ]

    monkeypatch.setattr(
        task_tools.database,
        "get_all_tasks",
        lambda: fake_tasks,
    )

    result = task_tools.list_tasks()

    assert result == {"tasks": fake_tasks}


def test_run_tool_rejects_invalid_json():
    with pytest.raises(
        ValueError,
        match="工具参数不是有效的 JSON"
    ):
        task_tools.run_tool(
            "list_tasks",
            "这不是合法的JSON"
        )

def test_run_tool_rejects_non_object_arguments():
    with pytest.raises(
        ValueError,
        match="工具参数必须是 JSON 对象"
    ):
        task_tools.run_tool("list_tasks", '["Learn Python"]')

# 测试 9：run_tool 能否正确调用 list_tasks
def test_run_tool_list_tasks(monkeypatch):
    fake_tasks = [
        {
            "id": 1,
            "title": "Learn Python",
            "done": False,
        }
    ]

    monkeypatch.setattr(
        task_tools.database,
        "get_all_tasks",
        lambda: fake_tasks,
    )

    result = task_tools.run_tool("list_tasks", "{}")

    assert json.loads(result) == {"tasks": fake_tasks}


# 测试 10：run_tool 能否正确调用 create_task
def test_run_tool_create_task(monkeypatch):
    def fake_add_task(title):
        return {
            "id": 3,
            "title": title,
            "done": False,
        }

    monkeypatch.setattr(
        task_tools.database,
        "add_task",
        fake_add_task,
    )

    result = task_tools.run_tool(
        "create_task",
        '{"title": "Learn Python"}',
    )

    assert json.loads(result) == {
        "id": 3,
        "title": "Learn Python",
        "done": False,
    }


# 测试 11：拒绝不存在的工具名称
def test_run_tool_rejects_unknown_tool():
    with pytest.raises(
        ValueError,
        match="不支持的工具名称"
    ):
        task_tools.run_tool("delete_everything", "{}")


# 测试 12：list_tasks 不允许接收额外参数
def test_run_tool_list_tasks_rejects_arguments():
    with pytest.raises(
        ValueError,
        match="list_tasks 不接受参数"
    ):
        task_tools.run_tool(
            "list_tasks",
            '{"title": "Learn Python"}',
        )


# 测试 13：create_task 不允许接收多余参数
def test_run_tool_create_task_rejects_extra_arguments():
    with pytest.raises(
        ValueError,
        match="create_task 参数不正确"
    ):
        task_tools.run_tool(
            "create_task",
            '{"title": "Learn Python", "id": 1}',
        )


# 测试 14：create_task 的 title 必须是字符串
def test_run_tool_create_task_rejects_non_string_title():
    with pytest.raises(
        ValueError,
        match="任务标题必须是字符串"
    ):
        task_tools.run_tool(
            "create_task",
            '{"title": 123}',
        )

# 测试 15：create_task 拒绝空字符串标题
def test_run_tool_create_task_rejects_empty_title():
    with pytest.raises(
        ValueError,
        match="任务标题不能为空"
    ):
        task_tools.run_tool(
            "create_task",
            '{"title": ""}',
        )


# 测试 16：create_task 拒绝纯空格标题
def test_run_tool_create_task_rejects_whitespace_title():
    with pytest.raises(
        ValueError,
        match="任务标题不能为空"
    ):
        task_tools.run_tool(
            "create_task",
            '{"title": "   "}',
        )


# 测试 17：create_task 拒绝超过 200 个字符的标题
def test_run_tool_create_task_rejects_long_title():
    title = "a" * 201
    arguments = json.dumps({"title": title})

    with pytest.raises(
        ValueError,
        match="任务标题不能超过200个字符"
    ):
        task_tools.run_tool("create_task", arguments)


# 测试 18：create_task 接受合法的边界长度标题
def test_run_tool_create_task_accepts_200_characters(monkeypatch):
    title = "a" * 200

    def fake_add_task(received_title):
        return {
            "id": 1,
            "title": received_title,
            "done": False,
        }

    monkeypatch.setattr(
        task_tools.database,
        "add_task",
        fake_add_task,
    )

    result = task_tools.run_tool(
        "create_task",
        json.dumps({"title": title}),
    )

    assert json.loads(result)["title"] == title

# 测试 19：create_task 直接调用时拒绝非字符串标题
def test_create_task_rejects_non_string_title():
    with pytest.raises(
        ValueError,
        match="任务标题必须是字符串"
    ):
        task_tools.create_task(123)

# 测试 20：工具名称必须是字符串
def test_run_tool_rejects_non_string_name():
    with pytest.raises(
        ValueError,
        match="工具名称必须是字符串"
    ):
        task_tools.run_tool(123, "{}")


# 测试 21：拒绝空工具名称
def test_run_tool_rejects_empty_name():
    with pytest.raises(
        ValueError,
        match="工具名称不能为空"
    ):
        task_tools.run_tool("", "{}")


# 测试 22：拒绝只有空格的工具名称
def test_run_tool_rejects_whitespace_name():
    with pytest.raises(
        ValueError,
        match="工具名称不能为空"
    ):
        task_tools.run_tool("   ", "{}")


# 测试 23：JSON 参数必须是字符串
def test_run_tool_rejects_non_string_arguments():
    with pytest.raises(
        ValueError,
        match="工具参数必须是 JSON 字符串"
    ):
        task_tools.run_tool("list_tasks", 123)

# 测试 24：TOOLS 必须是列表
def test_tools_definition_is_a_list():
    assert isinstance(task_tools.TOOLS, list)


# 测试 25：工具名称不能重复
def test_tools_names_are_unique():
    names = [tool["name"] for tool in task_tools.TOOLS]
    assert len(names) == len(set(names))


# 测试 26：必须定义 list_tasks
def test_tools_contains_list_tasks():
    names = [tool["name"] for tool in task_tools.TOOLS]
    assert "list_tasks" in names


# 测试 27：必须定义 create_task
def test_tools_contains_create_task():
    names = [tool["name"] for tool in task_tools.TOOLS]
    assert "create_task" in names


# 测试 28：create_task 必须要求 title 参数
def test_create_task_schema_requires_title():
    create_tool = next(
        tool for tool in task_tools.TOOLS
        if tool["name"] == "create_task"
    )

    assert "title" in create_tool["parameters"]["required"]


# 测试 29：create_task 的 title 必须是字符串
def test_create_task_schema_title_type_is_string():
    create_tool = next(
        tool for tool in task_tools.TOOLS
        if tool["name"] == "create_task"
    )

    title_schema = create_tool["parameters"]["properties"]["title"]

    assert title_schema["type"] == "string"


# 测试 30：create_task 不允许额外参数
def test_create_task_schema_rejects_additional_properties():
    create_tool = next(
        tool for tool in task_tools.TOOLS
        if tool["name"] == "create_task"
    )

    assert create_tool["parameters"]["additionalProperties"] is False


# 测试 31：list_tasks 不需要任何参数
def test_list_tasks_schema_has_no_required_parameters():
    list_tool = next(
        tool for tool in task_tools.TOOLS
        if tool["name"] == "list_tasks"
    )

    assert list_tool["parameters"]["required"] == []
    assert list_tool["parameters"]["properties"] == {}