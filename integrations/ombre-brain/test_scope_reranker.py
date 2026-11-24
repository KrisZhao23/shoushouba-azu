from collections import OrderedDict
from unittest import IsolatedAsyncioTestCase

from scope_reranker import ScopeReranker, decision_views


class ScopeSelectionTest(IsolatedAsyncioTestCase):
    async def test_explicit_support_multi_object_and_two_view_fallback(self):
        rows = [
            {"title": "Shared heading", "text": "**Archive.** #changed Store the original. [ref](https://example.org/x)"},
            {"title": "Shared heading", "text": "**Transfer.** #changed Send the checksum. Keep the receipt."},
            {"title": "Archive.", "text": "#changed Keep the original."},
        ]
        views = [decision_views(row) for row in rows]
        self.assertNotIn("http", views[0][0])
        self.assertNotIn("#changed", views[0][0])
        self.assertFalse(views[2][1])  # An inherited heading cannot support a fallback.
        ranker = ScopeReranker.__new__(ScopeReranker)
        ranker.view_vectors = OrderedDict()
        scores = dict(zip((v[0] for v in views), (4, 2.9, 2.2)))
        scores.update({views[1][2]: 3.2, views[2][2]: 3.2})
        ranker.logit = lambda _query, view: scores[view]
        horizontal, vertical = [1., 0.], [0., 1.]
        calls = []

        async def embed(text):
            calls.append(text)
            return vertical if text == views[1][2] else horizontal

        self.assertEqual(await ranker.select("how to deal with both?", rows, embed, .55), rows[:2])
        self.assertFalse(calls)
        scores.update({k: -1 for k in scores})
        for _ in range(2):
            self.assertEqual(await ranker.select("the previous arrangement?", rows, embed, .55), rows[:1])
        self.assertEqual(calls.count(views[0][2]), 1)
        self.assertEqual(await ranker.select("Transfer", rows, embed, .55), [rows[1]])


if __name__ == "__main__":
    import unittest
    unittest.main()
