import unittest
from unittest.mock import patch

from omnis.core.tool_loop import ToolLoop


class FakeRegistry:
    def get_tool_definitions(self):
        return []


class FakeProvider:
    def __init__(self, response=None):
        self.response = response or {
            "content": "Research completed.",
            "tool_calls": [],
        }
        self.calls = []

    def chat_with_tools(self, messages, tools):
        self.calls.append(messages)
        return self.response


class FakeExecutor:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def execute(self, tool_name, arguments):
        self.calls.append((tool_name, arguments))
        return self.result


class TestForcedResearch(unittest.TestCase):

    def setUp(self):
        self.question = "Research the semiconductor industry."

        self.messages = [
            {"role": "system", "content": "You are OMNIS."},
            {"role": "user", "content": self.question},
        ]

        self.successful_result = {
            "success": True,
            "result": {
                "query": self.question,
                "as_of_date": None,
                "sources": [
                    {
                        "title": "Semiconductor Industry Report",
                        "url": "https://example.com/semiconductors",
                        "snippet": "Industry research report.",
                        "content": (
                            "The semiconductor industry continues "
                            "to develop across several market segments. "
                        ) * 10,
                        "read_successfully": True,
                        "published_date": None,
                    }
                ],
            },
        }

    def make_loop(self, provider_response=None, executor_result=None):
        if executor_result is None:
            executor_result = self.successful_result

        self.provider = FakeProvider(provider_response)
        self.executor = FakeExecutor(executor_result)

        return ToolLoop(
            provider=self.provider,
            registry=FakeRegistry(),
            executor=self.executor,
            max_rounds=3,
        )

    def test_forced_research_executes_before_qwen(self):
        loop = self.make_loop()

        with patch.object(
            loop,
            "_verify_research_answer",
            return_value="VERIFIED REPORT",
        ) as verifier:

            answer = loop.run(
                self.messages,
                force_research=True,
            )

        self.assertEqual(answer, "VERIFIED REPORT")

        self.assertEqual(
            self.executor.calls,
            [
                (
                    "web_research",
                    {"query": self.question},
                )
            ],
        )

        self.assertEqual(len(self.provider.calls), 1)

        model_messages = self.provider.calls[0]

        self.assertEqual(model_messages[-2]["role"], "assistant")
        self.assertEqual(model_messages[-1]["role"], "tool")

        forced_call = model_messages[-2]["tool_calls"][0]

        self.assertEqual(
            forced_call["function"]["name"],
            "web_research",
        )

        verifier.assert_called_once()

        verification_arguments = verifier.call_args.kwargs

        self.assertIsNone(
            verification_arguments["as_of_date"]
        )

        self.assertIn(
            "https://example.com/semiconductors",
            verification_arguments["source_records"],
        )

        self.assertIn(
            "https://example.com/semiconductors",
            verification_arguments["verified_urls"],
        )

    def test_failed_forced_research_stops_execution(self):
        failed_result = {
            "success": False,
            "error": "Search provider unavailable.",
        }

        loop = self.make_loop(executor_result=failed_result)

        with patch.object(
            loop,
            "_verify_research_answer",
        ) as verifier:

            answer = loop.run(
                self.messages,
                force_research=True,
            )

        self.assertIn("could not complete", answer.lower())
        self.assertIn("Search provider unavailable", answer)

        self.assertEqual(len(self.executor.calls), 1)
        self.assertEqual(len(self.provider.calls), 0)

        verifier.assert_not_called()

    def test_normal_chat_does_not_force_research(self):
        response = {
            "content": "This is a normal local response.",
            "tool_calls": [],
        }

        loop = self.make_loop(provider_response=response)

        with patch.object(
            loop,
            "_verify_research_answer",
        ) as verifier:

            answer = loop.run(self.messages)

        self.assertEqual(
            answer,
            "This is a normal local response.",
        )

        self.assertEqual(len(self.executor.calls), 0)
        self.assertEqual(len(self.provider.calls), 1)

        verifier.assert_not_called()

    def test_invalid_force_research_type_is_rejected(self):
        loop = self.make_loop()

        with self.assertRaises(TypeError):
            loop.run(
                self.messages,
                force_research="yes",
            )

        self.assertEqual(len(self.executor.calls), 0)
        self.assertEqual(len(self.provider.calls), 0)

    def test_forced_research_without_as_of_date_reaches_verifier(self):
        loop = self.make_loop()

        with patch.object(
            loop,
            "_verify_research_answer",
            return_value="VERIFIED REPORT",
        ) as verifier:

            answer = loop.run(
                self.messages,
                force_research=True,
            )

        self.assertEqual(answer, "VERIFIED REPORT")

        verifier.assert_called_once()

        self.assertIsNone(
            verifier.call_args.kwargs["as_of_date"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
