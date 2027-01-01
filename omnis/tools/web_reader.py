
import ipaddress
import socket
import json

import requests

from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin


class WebPageReader:
    """Safely retrieves webpages and extracts readable content and metadata."""

    def __init__(
        self,
        max_characters: int = 12000,
        max_bytes: int = 2_000_000,
        max_redirects: int = 5,
    ):
        self.max_characters = max_characters
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects

        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
            )
        }

    def _validate_url(self, url):
        """Validate URL scheme, port and resolved IP addresses."""

        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are allowed.")

        if not parsed.hostname:
            raise ValueError("Invalid webpage URL.")

        if parsed.username or parsed.password:
            raise ValueError("URLs containing credentials are not allowed.")

        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError("Invalid URL port.") from error

        if port is not None and port not in (80, 443):
            raise ValueError("Non-standard URL ports are blocked.")

        hostname = parsed.hostname

        try:
            addresses = socket.getaddrinfo(
                hostname,
                port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
        except socket.gaierror as error:
            raise RuntimeError(
                f"Could not resolve webpage hostname: {error}"
            ) from error

        if not addresses:
            raise ValueError("Hostname did not resolve to an IP address.")

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                raise ValueError(
                    "Access to private or non-public IP addresses is blocked."
                )

        return parsed

    def _download(self, url):
        """Download a webpage with redirect and size restrictions."""

        current_url = url

        for redirect_count in range(self.max_redirects + 1):

            self._validate_url(current_url)

            response = requests.get(
                current_url,
                headers=self.headers,
                timeout=(5, 15),
                allow_redirects=False,
                stream=True,
            )

            try:
                if response.status_code in (301, 302, 303, 307, 308):

                    location = response.headers.get("Location")

                    if not location:
                        raise RuntimeError(
                            "Redirect response did not contain a destination."
                        )

                    if redirect_count >= self.max_redirects:
                        raise RuntimeError("Too many webpage redirects.")

                    current_url = urljoin(current_url, location)
                    continue

                response.raise_for_status()

                content_type = response.headers.get(
                    "Content-Type", ""
                ).lower()

                if "text/html" not in content_type:
                    raise ValueError(
                        "The URL did not return an HTML webpage."
                    )

                content_length = response.headers.get("Content-Length")

                if content_length:
                    if int(content_length) > self.max_bytes:
                        raise ValueError(
                            "Webpage exceeds the maximum download size."
                        )

                chunks = []
                downloaded = 0

                for chunk in response.iter_content(8192):

                    if not chunk:
                        continue

                    downloaded += len(chunk)

                    if downloaded > self.max_bytes:
                        raise ValueError(
                            "Webpage exceeded the maximum download size."
                        )

                    chunks.append(chunk)

                body = b"".join(chunks)

                encoding = response.encoding or "utf-8"

                return (
                    body.decode(encoding, errors="replace"),
                    response.url,
                )

            finally:
                response.close()

        raise RuntimeError("Could not retrieve webpage.")

    @staticmethod
    def _extract_publication_date(soup):
        """Extract publication date without confusing it with modification date."""

        # 1. Check JSON-LD structured data.
        for script in soup.find_all(
            "script",
            type="application/ld+json",
        ):
            try:
                data = json.loads(script.string or script.get_text())

            except (json.JSONDecodeError, TypeError):
                continue

            def inspect_jsonld(value):
                if isinstance(value, dict):

                    published = value.get("datePublished")

                    if isinstance(published, str) and published.strip():
                        return published.strip()

                    for nested in value.values():
                        result = inspect_jsonld(nested)

                        if result:
                            return result

                elif isinstance(value, list):

                    for item in value:
                        result = inspect_jsonld(item)

                        if result:
                            return result

                return None

            publication_date = inspect_jsonld(data)

            if publication_date:
                return {
                    "published_date": publication_date,
                    "publication_date_source": "json_ld",
                }

        # 2. Check Open Graph and common publication metadata.
        metadata_names = [
            ("property", "article:published_time"),
            ("name", "datePublished"),
            ("name", "pubdate"),
            ("name", "publishdate"),
            ("name", "date"),
            ("itemprop", "datePublished"),
        ]

        for attribute, value in metadata_names:

            tag = soup.find(
                "meta",
                attrs={attribute: value},
            )

            if tag:
                date_value = tag.get("content", "").strip()

                if date_value:
                    return {
                        "published_date": date_value,
                        "publication_date_source": "html_metadata",
                    }

        # 3. Check semantic HTML time elements.
        time_tag = soup.find("time", attrs={"datetime": True})

        if time_tag:
            date_value = time_tag.get("datetime", "").strip()

            if date_value:
                return {
                    "published_date": date_value,
                    "publication_date_source": "html_time",
                }

        return {
            "published_date": None,
            "publication_date_source": "unknown",
        }

    def read(self, url: str) -> dict:
        """Download webpage and extract content and publication metadata."""

        if not isinstance(url, str):
            raise ValueError("URL must be a string.")

        url = url.strip()

        if not url:
            raise ValueError("URL cannot be empty.")

        try:
            html, final_url = self._download(url)

            soup = BeautifulSoup(html, "html.parser")

            # Extract metadata before removing scripts and other elements.
            publication_metadata = self._extract_publication_date(soup)

            # Remove non-content elements.
            for element in soup([
                "script",
                "style",
                "nav",
                "footer",
                "header",
                "aside",
                "noscript",
                "iframe",
                "form",
                "svg",
            ]):
                element.decompose()

            title = (
                soup.title.get_text(" ", strip=True)
                if soup.title
                else "Untitled webpage"
            )

            main_content = (
                soup.find("article")
                or soup.find("main")
                or soup.body
                or soup
            )

            text = main_content.get_text(
                separator=" ",
                strip=True,
            )

            text = " ".join(text.split())

            return {
                "title": title,
                "url": final_url,
                "content": text[:self.max_characters],
                "content_length": len(text),
                "truncated": len(text) > self.max_characters,
                **publication_metadata,
            }

        except requests.RequestException as error:
            raise RuntimeError(
                f"Could not read webpage: {error}"
            ) from error
