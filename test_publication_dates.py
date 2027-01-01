
from omnis.tools.web_reader import WebPageReader


reader = WebPageReader()

urls = [
    "https://www.deloitte.com/us/en/insights/industry/technology/technology-media-telecom-outlooks/semiconductor-industry-outlook.html",
    "https://www.semiconductors.org/policies/tax/market-data/",
    "https://example.com",
]

for url in urls:

    print("\n" + "=" * 60)
    print("URL:", url)

    try:
        result = reader.read(url)

        print("TITLE:", result["title"])
        print("PUBLISHED DATE:", result["published_date"])
        print(
            "DATE SOURCE:",
            result["publication_date_source"]
        )
        print("CONTENT LENGTH:", result["content_length"])

    except Exception as error:
        print("ERROR:", error)
