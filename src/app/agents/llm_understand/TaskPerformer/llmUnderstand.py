from app.agents.understand_query import understand_query


def getQueryIntent(query: str, validationErrors=None):
    return understand_query(query)