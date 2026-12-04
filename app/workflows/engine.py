from typing import Any, Callable


class WorkflowEngine:
    def __init__(self, max_steps: int = 10):
        if not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps < 1:
            raise ValueError("max_steps must be a positive integer.")

        self.max_steps = max_steps
        self.actions: dict[str, Callable[..., Any]] = {}

    def register_action(self, name: str, fn: Callable[..., Any]):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Action name must be a non-empty string.")

        if not callable(fn):
            raise ValueError("Action must be callable.")

        name = name.strip()

        if name in self.actions:
            raise ValueError("Action is already registered.")

        self.actions[name] = fn

    def _resolve_ref(self, arg: Any, ctx: dict[str, Any]) -> Any:
        if isinstance(arg, dict):
            if "$ref" in arg:
                if set(arg) != {"$ref"}:
                    raise ValueError("Invalid workflow reference format.")

                key = arg["$ref"]

                if not isinstance(key, str) or key not in ctx:
                    raise ValueError("Workflow reference not found.")

                return ctx[key]

            return {
                k: self._resolve_ref(v, ctx)
                for k, v in arg.items()
            }

        if isinstance(arg, list):
            return [
                self._resolve_ref(item, ctx)
                for item in arg
            ]
        return arg

    def run(self, steps: list[dict[str, Any]]) -> dict[str, Any]:
        context: dict[str, Any] = {}
        results: list[dict[str, Any]] = []
        completed_steps = 0

        try:
            # 顶层入参校验
            if not isinstance(steps, list) or not steps:
                raise ValueError("Workflow steps cannot be empty.")
            if len(steps) > self.max_steps:
                raise ValueError(f"A workflow can contain at most {self.max_steps} steps.")

            for index, step in enumerate(steps, start=1):
                if not isinstance(step, dict):
                    raise ValueError(f"Step {index} must be an object.")

                allowed_keys = {"action", "arguments", "save_as"}
                if not set(step.keys()).issubset(allowed_keys):
                    raise ValueError(f"Step {index} contains unsupported fields.")

                action_name = step.get("action")
                arguments = step.get("arguments", {})
                save_as = step.get("save_as")

                # 字段合法性校验
                if not isinstance(action_name, str) or not action_name.strip():
                    raise ValueError(f"Step {index} has an invalid action.")
                action_name = action_name.strip()
                if not isinstance(arguments, dict):
                    raise ValueError(f"Step {index} arguments must be an object.")

                if save_as is not None:
                    if (
                        not isinstance(save_as, str)
                        or not save_as
                        or not save_as.replace("_", "").isalnum()
                        or save_as in context
                    ):
                        raise ValueError(f"Step {index} has an invalid or duplicate save_as.")

                # 动作注册校验
                if action_name not in self.actions:
                    raise ValueError("Action is not registered.")

                # 解析参数引用
                resolved_args = self._resolve_ref(arguments, context)

                # 执行动作
                output = self.actions[action_name](**resolved_args)
                completed_steps += 1
                if save_as:
                    context[save_as] = output
                results.append({"status": "success", "output": output})

        except Exception as e:
            results.append({"status": "failed", "error": str(e)})
            return {
                "status": "failed",
                "completed_steps": completed_steps,
                "context": context,
                "results": results,
            }

        return {
            "status": "success",
            "completed_steps": completed_steps,
            "context": context,
            "results": results,
        }
