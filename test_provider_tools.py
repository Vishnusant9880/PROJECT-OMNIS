
from omnis.intelligence.provider import OllamaProvider
from omnis.tools.registry import ToolRegistry
from omnis.tools.builtins import register_builtin_tools


provider = OllamaProvider()

registry = ToolRegistry()
register_builtin_tools(registry)

messages = [
    {
        "role": "user",
        "content": (
            "Search the internet for the latest semiconductor "
            "industry news. Use the web_search tool."
        )
    }
]

print("\nTESTING QWEN TOOL CALLING THROUGH OMNIS PROVIDER")

response = provider.chat_with_tools(
    messages,
    registry.get_tool_definitions(),
)

print("\nMODEL CONTENT:")
print(response["content"])

print("\nSTRUCTURED TOOL CALLS:")
print(response["tool_calls"])

print("\nRESPONSE ROLE:")
print(response["role"])

if response["tool_calls"]:
    print("\nSUCCESS: Structured tool call received.")
else:
    print("\nWARNING: No tool call was returned.")
