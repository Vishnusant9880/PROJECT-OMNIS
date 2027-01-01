
class ToolExecutor:
    """Validates and executes tools registered with OMNIS."""

    def __init__(self, registry):
        self.registry = registry

    def execute(self, tool_name, arguments):
        """Validate a tool request and execute its handler."""

        # 1. Check whether the tool is registered.
        try:
            handler = self.registry.get_handler(tool_name)
        except (ValueError, TypeError):
            return {
                "success": False,
                "error": f"Tool not allowed: {tool_name}",
            }

        # 2. Arguments must be a dictionary.
        if not isinstance(arguments, dict):
            return {
                "success": False,
                "error": "Tool arguments must be a JSON object.",
            }

        # 3. Retrieve the registered schema.
        tool = self.registry._tools[tool_name]
        schema = tool["parameters"]

        properties = schema.get("properties", {})
        required = schema.get("required", [])

        # 4. Check required arguments.
        missing = [
            key for key in required
            if key not in arguments
        ]

        if missing:
            return {
                "success": False,
                "error": f"Missing required arguments: {missing}",
            }

        # 5. Reject unexpected arguments.
        unexpected = [
            key for key in arguments
            if key not in properties
        ]

        if unexpected:
            return {
                "success": False,
                "error": f"Unexpected arguments: {unexpected}",
            }

        # 6. Validate argument types.
        type_checks = {
            "string": lambda value: isinstance(value, str),
            "integer": lambda value: (
                isinstance(value, int)
                and not isinstance(value, bool)
            ),
            "number": lambda value: (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
            ),
            "boolean": lambda value: isinstance(value, bool),
            "object": lambda value: isinstance(value, dict),
            "array": lambda value: isinstance(value, list),
        }

        for key, value in arguments.items():

            expected_type = properties[key].get("type")
            validator = type_checks.get(expected_type)

            if validator is None:
                return {
                    "success": False,
                    "error": (
                        f"Unsupported schema type for argument: {key}"
                    ),
                }

            if not validator(value):
                return {
                    "success": False,
                    "error": (
                        f"Invalid type for '{key}'. "
                        f"Expected {expected_type}."
                    ),
                }

        # 7. Execute the approved handler.
        try:
            result = handler(**arguments)

            return {
                "success": True,
                "result": result,
            }

        except Exception as error:
            return {
                "success": False,
                "error": f"Tool execution failed: {error}",
            }
