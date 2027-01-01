import json
import re


class ToolLoop:
    """Coordinates Qwen tool requests and validates research URLs."""

    def __init__(
        self,
        provider,
        registry,
        executor,
        max_rounds=5,
    ):
        self.provider = provider
        self.registry = registry
        self.executor = executor
        self.max_rounds = max_rounds

    @staticmethod
    def _extract_urls(text):
        """Extract HTTP/HTTPS URLs from model-generated text."""

        pattern = r'https?://[^\s<>"\')\]]+'

        urls = re.findall(pattern, text)

        return {
            url.rstrip(".,;:!?")
            for url in urls
        }

    @staticmethod
    def _collect_source_urls(result):
        """Collect URLs from successful tool results."""

        urls = set()

        def inspect(value):
            if isinstance(value, dict):
                for key, item in value.items():

                    if key == "url" and isinstance(item, str):
                        if item.startswith(("http://", "https://")):
                            urls.add(item)

                    else:
                        inspect(item)

            elif isinstance(value, list):
                for item in value:
                    inspect(item)

        if result.get("success"):
            inspect(result.get("result", {}))

        return urls

    def run(self, messages):
        """Run the model-tool interaction and validate source URLs."""

        conversation = list(messages)

        tool_definitions = self.registry.get_tool_definitions()

        verified_urls = set()
        research_performed = False
        research_succeeded = False

        correction_attempts = 0
        max_correction_attempts = 1

        for round_number in range(self.max_rounds):

            response = self.provider.chat_with_tools(
                conversation,
                tool_definitions,
            )

            tool_calls = response.get("tool_calls", [])

            print(f"\n[OMNIS] Tool round: {round_number + 1}")
            print(f"[OMNIS] Tool calls received: {len(tool_calls)}")

            # Handle normal model responses.
            if not tool_calls:

                answer = response.get("content", "").strip()

                print("[OMNIS] Model returned a normal response.")

                if not research_performed:
                    return answer

                print(
                    f"[OMNIS] Retrieved source URLs: "
                    f"{len(verified_urls)}"
                )

                # Prevent answers based on failed research.
                if not research_succeeded or not verified_urls:

                    print(
                        "[OMNIS] Research failed: "
                        "No verified sources were retrieved."
                    )

                    return (
                        "I couldn't retrieve reliable web sources "
                        "for this question. I therefore cannot verify "
                        "the requested information. Please try again."
                    )

                cited_urls = self._extract_urls(answer)

                unverified_urls = cited_urls - verified_urls

                print(
                    f"[OMNIS] Unverified URLs: "
                    f"{len(unverified_urls)}"
                )

                # Print the exact URLs that failed validation.
                if unverified_urls:
                    print("[OMNIS] REJECTED URLS:")

                    for url in sorted(unverified_urls):
                        print(f"  - {url}")

                # Accept only answers containing verified URLs.
                if not unverified_urls:
                    print(
                        "[OMNIS] Source URL validation passed."
                    )
                    return answer

                # Give Qwen one opportunity to correct citations.
                if correction_attempts < max_correction_attempts:

                    correction_attempts += 1

                    allowed_sources = "\n".join(
                        sorted(verified_urls)
                    )

                    invalid_sources = "\n".join(
                        sorted(unverified_urls)
                    )

                    print(
                        "[OMNIS] Requesting correction of "
                        "unverified URLs."
                    )

                    conversation.append({
                        "role": "assistant",
                        "content": answer,
                    })

                    conversation.append({
                        "role": "user",
                        "content": (
                            "Your previous answer contained URLs "
                            "that were not returned by OMNIS tools.\n\n"

                            f"UNVERIFIED URLS:\n{invalid_sources}\n\n"

                            f"ALLOWED SOURCE URLS:\n{allowed_sources}\n\n"

                            "Rewrite your answer using only URLs "
                            "from the allowed source list. Copy each "
                            "URL exactly as provided. Do not invent, "
                            "modify or add URLs.\n\n"

                            "Preserve supported findings and their "
                            "publication dates. If the available "
                            "sources do not support a claim, state "
                            "that clearly."
                        ),
                    })

                    continue

                raise RuntimeError(
                    "Research answer rejected: Qwen continued "
                    "to produce unverified source URLs:\n"
                    + "\n".join(sorted(unverified_urls))
                )

            # Preserve the assistant's original tool-call message.
            assistant_message = {
                "role": "assistant",
                "content": response.get("content", ""),
                "tool_calls": tool_calls,
            }

            conversation.append(assistant_message)

            for tool_call in tool_calls:

                function = tool_call.get("function", {})
                tool_name = function.get("name")
                arguments = function.get("arguments", {})

                print(f"[OMNIS] Requested tool: {tool_name}")
                print(f"[OMNIS] Arguments: {arguments}")

                if tool_name in ("web_search", "web_research"):
                    research_performed = True

                if not isinstance(arguments, dict):
                    result = {
                        "success": False,
                        "error": "Tool arguments must be an object.",
                    }

                else:
                    result = self.executor.execute(
                        tool_name,
                        arguments,
                    )

                print("\n[OMNIS] Tool execution result:")
                print(
                    json.dumps(
                        result,
                        indent=4,
                        ensure_ascii=False,
                    )
                )

                # Only collect URLs from successful tool results.
                if tool_name in ("web_search", "web_research"):

                    if result.get("success"):
                        research_succeeded = True

                    verified_urls.update(
                        self._collect_source_urls(result)
                    )

                # Return the tool result to Qwen.
                conversation.append({
                    "role": "tool",
                    "tool_name": tool_name,
                    "content": json.dumps(
                        result,
                        ensure_ascii=False,
                    ),
                })

        raise RuntimeError(
            "Tool execution exceeded the maximum of "
            f"{self.max_rounds} rounds."
        )