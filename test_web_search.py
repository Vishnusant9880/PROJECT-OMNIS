
from omnis.tools.web_search import WebSearchEngine


search_engine = WebSearchEngine(max_results=5)

print("\n====================================")
print(" PROJECT OMNIS - WEB SEARCH TEST")
print("====================================")

query = input("\nEnter your search query: ")

try:
    results = search_engine.search(query)

    if not results:
        print("\nNo results found.")
    else:
        print(f"\nFound {len(results)} results:\n")

        for index, result in enumerate(results, start=1):
            print(f"\nRESULT {index}")
            print("-" * 40)
            print("Title:", result["title"])
            print("URL:", result["url"])
            print("Description:", result["snippet"])

except (RuntimeError, ValueError) as error:
    print("\nSEARCH ERROR:", error)
