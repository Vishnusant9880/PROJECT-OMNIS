from omnis.tools.research_engine import ResearchEngine


researcher = ResearchEngine(
    max_results=5,
    max_pages=3,
)

print("\n====================================")
print(" PROJECT OMNIS - RESEARCH ENGINE")
print("====================================")

query = input("\nWhat should OMNIS research? ")

try:
    report = researcher.research(query)

    print("\nRESEARCH RESULTS")
    print("=" * 60)

    print("Query:", report["query"])
    print("Search results:", report["total_search_results"])

    for index, source in enumerate(
        report["sources"], start=1
    ):
        print(f"\nSOURCE {index}")
        print("-" * 60)

        print("Title:", source["title"])
        print("URL:", source["url"])

        if source.get("error"):
            print("Error:", source["error"])
        else:
            print("Content:")
            print(source["content"][:1500])

except (RuntimeError, ValueError) as error:
    print("\nRESEARCH ERROR:", error)