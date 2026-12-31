
from omnis.memory.database import MemoryDatabase

memory = MemoryDatabase()

# Display existing conversations
print("\nEXISTING CONVERSATIONS:")

for conversation in memory.list_conversations():
    print(conversation)

# Create two independent conversations
chat1 = memory.create_conversation("Personal Chat")
chat2 = memory.create_conversation("Programming Chat")

# Save different messages
memory.save_message(chat1, "user", "I love RDR2.")

memory.save_message(
    chat2,
    "user",
    "I am learning Python."
)

print("\nPERSONAL CHAT:")
print(memory.load_messages(chat1))

print("\nPROGRAMMING CHAT:")
print(memory.load_messages(chat2))

memory.close()
