from app.memory.sqlite_memory import saveMessage


def memorySaverNode(state):

    saveMessage(
        state["sessionId"],
        "user",
        state["query"],
    )

    response = state.get("responseGenerator", {})

    text = (
        response.get("introduction", "")
        + "\n"
        + response.get("closing", "")
    )

    saveMessage(
        state["sessionId"],
        "assistant",
        text,
    )

    return {}