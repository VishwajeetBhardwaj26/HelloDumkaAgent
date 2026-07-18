from app.memory.sqlite_memory import getRecentMessages


def memoryLoaderNode(state):

    sessionId = state["sessionId"]

    memory = getRecentMessages(
        sessionId,
        limit=12,
    )

    return {
        "memory": memory
    }