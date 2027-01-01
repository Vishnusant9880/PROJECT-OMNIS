
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse


class WebPageReader:
    """Extracts readable text from webpages."""

    def __init__(self, max_characters: int = 12000):
        self.max_characters = max_characters

        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
            )
        }

    def read(self, url: str) -> dict:
        """Download a webpage and extract its readable text."""

        parsed_url = urlparse(url)

        if parsed_url.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed_url.hostname:
            raise ValueError("Invalid webpage URL.")

        try:
            response = requests.get(
                url,
                headers=self.headers,
                timeout=20,
                allow_redirects=True,
            )

            response.raise_for_status()

            # Check the final destination after redirects.
            final_url = urlparse(response.url)

            if final_url.scheme not in ("http", "https"):
                raise ValueError("Invalid redirect destination.")

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "text/html" not in content_type:
                raise ValueError("The URL did not return an HTML webpage.")

            soup = BeautifulSoup(response.text, "html.parser")

            # Remove elements that usually do not contain article text.
            for element in soup([
                "script",
                "style",
                "nav",
                "footer",
                "header",
                "aside",
                "noscript",
            ]):
                element.decompose()

            title = (
                soup.title.get_text(strip=True)
                if soup.title
                else "Untitled webpage"
            )

            text = soup.get_text(separator=" ", strip=True)

            # Remove excessive whitespace.
            text = " ".join(text.split())

            return {
                "title": title,
                "url": response.url,
                "content": text[:self.max_characters],
            }

        except requests.RequestException as error:
            raise RuntimeError(
                f"Could not read webpage: {error}"
            ) from error
