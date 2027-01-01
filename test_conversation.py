
from omnis.intelligence.provider import OllamaProvider
from omnis.core.conversation import ConversationManager


# Initialize OMNIS
provider = OllamaProvider()
conversation = ConversationManager(provider)


print("\n================================")
print("       PROJECT OMNIS")
print("================================")

print(f"Active conversation: {conversation.conversation_id}")

print("""
Commands:
  /new              Create a new conversation
  /list             List saved conversations
  /switch ID        Switch conversations
  /reset            Clear active conversation
  /research QUERY   Research the internet using OMNIS
  /exit             Exit OMNIS
""")


try:
    while True:

        user_input = input("\nYou: ").strip()

        if not user_input:
            continue

        # Exit OMNIS
        if user_input == "/exit":
            break

        # Create a new conversation
        elif user_input == "/new":

            title = input("Conversation title: ").strip()

            if not title:
                title = "New Conversation"

            chat_id = conversation.new_conversation(title)

            print(f"Created conversation: {chat_id}")

        # List saved conversations
        elif user_input == "/list":

            print("\nSAVED CONVERSATIONS:")

            for chat in conversation.list_conversations():

                print(f"\nTitle: {chat[1]}")
                print(f"ID: {chat[0]}")
                print(f"Created: {chat[2]}")

        # Switch to an existing conversation
        elif user_input.startswith("/switch "):

            chat_id = user_input[8:].strip()

            try:
                conversation.switch_conversation(chat_id)
                print("Switched conversation successfully.")

            except ValueError as error:
                print(f"Error: {error}")

        # Reset active conversation
        elif user_input == "/reset":

            confirm = input(
                "Clear this conversation? Type YES to confirm: "
            )

            if confirm == "YES":
                conversation.reset()
                print("Active conversation cleared.")
            else:
                print("Cancelled.")

        # Internet research
        elif user_input.startswith("/research "):

            question = user_input[len("/research "):].strip()

            if not question:
                print("Please enter a research question.")
                continue

            try:
                print("\nOMNIS: Researching the internet...")

                response = conversation.research_and_answer(
                    question
                )

                print(f"\nOMNIS: {response}")

            except (RuntimeError, ValueError) as error:
                print(f"\nRESEARCH ERROR: {error}")

        # Normal conversation with local Qwen
        else:

            try:
                response = conversation.send(user_input)

                if response:
                    print(f"\nOMNIS: {response}")

            except RuntimeError as error:
                print(f"\nERROR: {error}")


finally:

    conversation.close()

    print("\nOMNIS session closed.")
