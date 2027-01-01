
from omnis.tools.web_search import WebSearchEngine
from omnis.tools.web_reader import WebPageReader


search_engine = WebSearchEngine(max_results=5)
reader = WebPageReader()

print("\nPROJECT OMNIS - WEB READER TEST")
print("--------------------------------")

query = input("\nSearch for something: ")

try:
    results = search_engine.search(query)

    if not results:
        print("No search results found.")
    else:
        for index, result in enumerate(results, start=1):
            print(f"\n{index}. {result['title']}")
            print(f"   {result['url']}")

        choice = int(input("\nWhich result should OMNIS read? "))

        if choice < 1 or choice > len(results):
            print("Invalid selection.")
        else:
            selected = results[choice - 1]

            page = reader.read(selected["url"])

            print("\nWEBPAGE CONTENT")
            print("=" * 60)
            print("TITLE:", page["title"])
            print("URL:", page["url"])
            print("\nCONTENT:")
            print(page["content"])

except (RuntimeError, ValueError) as error:
    print("\nERROR:", error)
