
from omnis.core.orchestrator import Orchestrator


orchestrator = Orchestrator()

print("\n================================")
print(" PROJECT OMNIS - ROUTER TEST")
print("================================")

while True:

    message = input("\nEnter a question (or exit): ").strip()

    if message.lower() == "exit":
        break

    route = orchestrator.route(message)

    print(f"OMNIS selected: {route.upper()}")
