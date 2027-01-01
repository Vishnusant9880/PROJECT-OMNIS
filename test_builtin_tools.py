
from omnis.tools.registry import ToolRegistry
from omnis.tools.executor import ToolExecutor
from omnis.tools.builtins import register_builtin_tools


# Initialize OMNIS tools
registry = ToolRegistry()
register_builtin_tools(registry)

executor = ToolExecutor(registry)


# Display available tools
print("\nREGISTERED TOOLS:")
print(registry.list_tools())


# Inspect the schema sent to Qwen
print("\nTOOL DEFINITIONS:")
print(registry.get_tool_definitions())


# Execute a real web search
print("\nEXECUTING WEB SEARCH...")

result = executor.execute(
    "web_search",
    {
        "query": "latest semiconductor industry news"
    }
)


print("\nSEARCH RESULT:")
print(result)

