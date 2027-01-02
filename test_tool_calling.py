import requests
import json

API_URL = "http://localhost:11434/api/chat"

tools = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the internet for current information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query."
                    }
                },
                "required": ["query"]
            }
        }
    }
]

payload = {
    "model": "qwen3.5:4b",
    "messages": [
        {
            "role": "user",
            "content": (
                "Find the latest semiconductor industry news. "
                "Use the web_search tool to search for it."
            )
        }
    ],
    "tools": tools,
    "stream": False,
    "think": False
}

try:
    response = requests.post(
        API_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()
    result = response.json()

    message = result.get("message", {})

    print("\nMODEL RESPONSE:")
    print(message.get("content", ""))

    print("\nTOOL CALLS:")
    print(json.dumps(
        message.get("tool_calls", []),
        indent=4
    ))

    print("\nDONE REASON:")
    print(result.get("done_reason"))

except requests.RequestException as error:
    print(f"API ERROR: {error}")