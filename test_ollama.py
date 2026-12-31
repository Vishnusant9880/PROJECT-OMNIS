
from omnis.intelligence.provider import OllamaProvider

ai = OllamaProvider()

print("\nPROJECT OMNIS - INTELLIGENCE TEST")
print("----------------------------------")

answer = ai.generate(
    "Introduce yourself in one short sentence."
)

print("\nQWEN:", answer)
