import unittest
from unittest.mock import patch

from app.agents.vector_filter.TaskPerformer.vectorFilter import applyVectorFilter


class ApplyVectorFilterTests(unittest.TestCase):
    @patch(
        "app.agents.vector_filter.TaskPerformer.vectorFilter.createQueryEmbedding",
        side_effect=EnvironmentError("missing credentials"),
    )
    @patch(
        "app.agents.vector_filter.TaskPerformer.vectorFilter.getMongoData",
        side_effect=RuntimeError("mongo unavailable"),
    )
    def test_returns_empty_result_when_dependencies_are_unavailable(
        self,
        mongo_mock,
        embedding_mock,
    ):
        result = applyVectorFilter({"services": ["plumber"]}, "plumber")

        self.assertFalse(result["hasData"])
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["results"], [])
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main()
