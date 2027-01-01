
from omnis.tools.registry import ToolRegistry
from omnis.tools.executor import ToolExecutor


# Create a test tool
def test_search(query):
    return f"Search executed for: {query}"


# Initialize registry
registry = ToolRegistry()

registry.register(
    name="web_search",
    description="Search the internet.",
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query."
            }
        },
        "required": ["query"],
        "additionalProperties": False
    },
    handler=test_search
)

executor = ToolExecutor(registry)


# Test 1: Valid execution
print("\nTEST 1: Valid tool call")
print(executor.execute(
    "web_search",
    {"query": "latest semiconductor news"}
))


# Test 2: Unknown tool
print("\nTEST 2: Unknown tool")
print(executor.execute(
    "delete_files",
    {"query": "important files"}
))


# Test 3: Missing argument
print("\nTEST 3: Missing required argument")
print(executor.execute(
    "web_search",
    {}
))


# Test 4: Unexpected argument
print("\nTEST 4: Unexpected argument")
print(executor.execute(
    "web_search",
    {
        "query": "semiconductor news",
        "command": "run something"
    }
))


# Test 5: Invalid argument type
print("\nTEST 5: Invalid argument type")
print(executor.execute(
    "web_search",
    {"query": 12345}
))
