
from omnis.tools.web_reader import WebPageReader


reader = WebPageReader(
    max_characters=5000,
    max_bytes=2_000_000,
)

test_urls = [
    "https://example.com",
    "https://www.semiconductors.org/news-events/latest-news/",
    "http://127.0.0.1",
    "http://localhost",
    "file:///C:/Windows/win.ini",
]

for url in test_urls:

    print("\n================================")
    print("Testing:", url)
    print("================================")

    try:
        result = reader.read(url)

        print("SUCCESS")
        print("Title:", result["title"])
        print("Final URL:", result["url"])
        print("Content length:", result["content_length"])
        print("Truncated:", result["truncated"])
        print("Content preview:")
        print(result["content"][:500])

    except Exception as error:
        print("BLOCKED / FAILED:", error)
