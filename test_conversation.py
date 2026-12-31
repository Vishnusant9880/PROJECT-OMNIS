
from omnis.intelligence.provider import OllamaProvider
from omnis.core.conversation import ConversationManager


provider = OllamaProvider()
conversation = ConversationManager(provider)

print("\nPROJECT OMNIS - PERSISTENT MEMORY")
print("----------------------------------")

print(f"Restored {len(conversation.messages)} previous messages.")

try:
    while True:
        user_input = input("\nYou: ")

        if user_input.lower() == "exit":
            break

        if user_input.lower() == "reset":
            conversation.reset()
            print("OMNIS: Conversation memory cleared.")
            continue

        try:
            response = conversation.send(user_input)
            print(f"\nOMNIS: {response}")

        except RuntimeError as error:
            print(f"\nERROR: {error}")

finally:
    conversation.close()
