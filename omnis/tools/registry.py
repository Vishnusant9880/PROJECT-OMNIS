
class ToolRegistry:
    """Defines and manages the tools available to OMNIS."""

    def __init__(self):
        self._tools = {}

    def register(self, name, description, parameters, handler):
        """Register a tool with its schema and execution handler."""

        if name in self._tools:
            raise ValueError(f"Tool already registered: {name}")

        if not callable(handler):
            raise TypeError("Tool handler must be callable.")

        self._tools[name] = {
            "description": description,
            "parameters": parameters,
            "handler": handler,
        }

    def get_tool_definitions(self):
        """Return tool definitions in Ollama-compatible format."""

        definitions = []

        for name, tool in self._tools.items():
            definitions.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool["description"],
                    "parameters": tool["parameters"],
                },
            })

        return definitions

    def get_handler(self, name):
        """Return a registered handler. Reject unknown tools."""

        if name not in self._tools:
            raise ValueError(f"Unregistered tool: {name}")

        return self._tools[name]["handler"]

    def list_tools(self):
        """Return registered tool names."""

        return list(self._tools.keys())
