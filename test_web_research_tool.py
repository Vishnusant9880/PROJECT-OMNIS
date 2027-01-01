
from omnis.tools.registry import ToolRegistry
from omnis.tools.executor import ToolExecutor
from omnis.tools.builtins import register_builtin_tools


registry = register_builtin_tools(ToolRegistry())
executor = ToolExecutor(registry)

print("\nREGISTERED TOOLS:")
print(registry.list_tools())

print("\nEXECUTING DEEP WEB RESEARCH...")

result = executor.execute(
    "web_research",
    {
        "query": "Semiconductor industry developments and AI chip trends"
    }
)

if not result["success"]:
    print("\nRESEARCH FAILED:")
    print(result["error"])
else:
    report = result["result"]

    print("\nRESEARCH SUMMARY:")
    print("Search results:", report["total_search_results"])
    print("Successfully read:", report["successfully_read"])
    print("Failed to read:", report["failed_to_read"])

    for index, source in enumerate(report["sources"], start=1):
        print(f"\nSOURCE {index}")
        print("Title:", source["title"])
        print("URL:", source["url"])
        print("Content length:", len(source["content"]))
        print("Content preview:")
        print(source["content"][:800])

        if source.get("error"):
            print("Reading error:", source["error"])
