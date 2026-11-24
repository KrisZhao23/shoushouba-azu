"""Run automatic breath ranking on a caller's current, tagged ledger paragraphs.

The caller reads the source of truth and verifies hits before display. The only
persistent index here is a project-local vector cache. Plaintext and locations
come from this request, including when an unchanged paragraph has moved.
"""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

# Support an isolated interpreter launched with python -I.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml
import jieba.posseg
from bm25_index import _JIEBA_AVAILABLE
from bucket_manager import BucketManager, _filesystem_turn
from embedding_engine import EmbeddingEngine
from ombrebrain.policy.surfacing import SurfacePolicyVM
from tools.breath.search import _VECTOR_QUERY_TOPK
from utils import count_tokens_approx


class LedgerView(BucketManager):
    """Feed the existing ranker the current snapshot without writing native Markdown buckets."""

    def __init__(self, config, buckets):
        super().__init__(config)
        self.buckets = buckets
        if not self._bm25 or not self._bm25.available or not _JIEBA_AVAILABLE:
            raise RuntimeError("Ledger search requires rank-bm25 and jieba")
        self._bm25.build(buckets)
        self._bm25_dirty = False

    async def list_all(self, include_archive=False):
        return self.buckets


def _loopback_url(value):
    url = urlsplit(value)
    if (url.scheme not in {"https", "http"} or url.hostname not in {"127.0.0.1", "::1", "localhost"}
            or url.username is not None or url.password is not None or url.fragment or url.query):
        raise ValueError("An explicit loopback embedding endpoint is required")
    return value


def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _bare_verb(query):
    # Consult a whole-word POS entry only. A named object or a longer proposal
    # continues through the normal keyword and semantic routes.
    word = query.strip().strip("。！？!?，,.…").strip()
    return not word.isascii() and jieba.posseg.dt.word_tag_tab.get(word) == "v"


def _configure_local_client(client):
    # Interactive lookups have a deadline; retry on a later turn.
    client.max_retries = 0
    client._client.follow_redirects = False


async def recall(project, records, query, endpoint, cache_dir, reranker=None):
    """Return exact current input rows in upstream rank order. Raise on lookup failure."""
    if not query.strip():
        return []
    base_url = _loopback_url(endpoint["base_url"])
    model, dim = endpoint["model"], int(endpoint["dimensions"])
    if not model or dim <= 0:
        raise ValueError("Expected an explicit embedding model and dimensions")
    project_key = os.path.normcase(str(Path(project).resolve(strict=True)))
    config = yaml.safe_load((Path(__file__).resolve().parents[1] / "config.example.yaml")
                            .read_text(encoding="utf-8-sig"))
    max_bytes = config.get("limits", {}).get("max_query_bytes", 0)
    if max_bytes and len(query.encode("utf-8")) > max_bytes:
        raise ValueError("Query exceeds the upstream byte limit")
    namespace = _digest(json.dumps([project_key, base_url, model, dim]))
    cache = Path(cache_dir).resolve() / namespace
    config["buckets_dir"] = str(cache)
    config["embedding"] = {"enabled": True, "db_path": str(cache / "vectors.sqlite3"),
                           "api_format": "openai_compat", "api_key": endpoint.get("api_key") or "local",
                           "base_url": base_url, "model": model, "dim": dim, "timeout_seconds": 5}
    buckets, bodies, record_hashes, sources = [], {}, {}, {}
    for row in records:
        text, title = row["text"], row["title"]
        tags = [tag.lstrip("#") for tag in row["tags"]]
        if not text.strip() or not tags:
            raise ValueError("Only nonempty tagged paragraphs are accepted")
        digest = _digest(text)
        bodies[digest] = text
        row_id = _digest(json.dumps([row["file"], row["line"], digest]))
        if row_id in sources:
            continue
        sources[row_id] = row
        record_hashes[row_id] = digest
        buckets.append({"id": row_id, "content": text, "metadata": {
            "name": title, "title": title, "tags": tags, "type": "dynamic",
        }})

    if not buckets and not cache.is_dir():
        return []
    # The upstream OS lease also protects concurrent cold starts and releases on process exit.
    engine = None
    try:
        async with _filesystem_turn(str(cache), "ledger-recall"):
            engine = EmbeddingEngine(config)
            # The supplied loopback OpenAI-compatible client bypasses system proxies.
            # Refuse redirects, even if a future SDK changes its redirect default.
            _configure_local_client(engine._backend._client)
            indexed = engine.list_content_hashes()
            for old in indexed.keys() - bodies.keys():
                engine.delete_embedding(old)
            for digest, text in bodies.items():
                if indexed.get(digest) != digest and not await engine.generate_and_store(digest, text):
                    raise RuntimeError("Could not index the current ledger paragraph")
            if not buckets:
                return []
            similarities = dict(await engine.search_similar_strict(
                query, top_k=_VECTOR_QUERY_TOPK, allowed_bucket_ids=set(bodies)))
        view = LedgerView(config, buckets)
        limits = config.get("surfacing", {})
        max_results = min(int(limits.get("breath_max_results") or 20), 50)
        # Source position is deliberately independent from vector identity.
        scores = {row_id: similarities[digest] for row_id, digest in record_hashes.items()
                  if digest in similarities}
        eligible = None
        if _bare_verb(query):
            eligible = {row_id for row_id, score in scores.items() if score >= view.vector_recall_threshold}
        matches = await view.search(query, limit=max_results, vector_scores=scores, allowed_bucket_ids=eligible)
        policy = SurfacePolicyVM.default()
        rows = [sources[m["id"]] for m in matches if policy.evaluate_bucket(m, mode="automatic").allowed]
        if reranker is not None:
            rows = await reranker.select(query, rows, engine._backend.generate_async, view.vector_recall_threshold)
    finally:
        if engine is not None:
            await engine._backend._client.close()

    budget = min(int(limits.get("breath_max_tokens") or 20000), 40000)
    results = []
    for row in rows:
        budget -= count_tokens_approx(row["text"])
        if budget < 0:
            break
        results.append(row)
    return results


if __name__ == "__main__":
    try:
        request = json.load(sys.stdin.buffer)
        hits = asyncio.run(recall(**request))
        sys.stdout.buffer.write(json.dumps(hits, ensure_ascii=False).encode("utf-8"))
    except Exception as exc:
        print(f"Ledger recall unavailable ({type(exc).__name__})", file=sys.stderr)
        sys.exit(1)
