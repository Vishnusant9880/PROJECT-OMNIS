
from omnis.memory.database import MemoryDatabase

memory = MemoryDatabase()

memory.save_message("user", "My name is Alex.")
memory.save_message("assistant", "Nice to meet you, Alex.")

print("Stored messages:")
print(memory.load_messages())

memory.close()
