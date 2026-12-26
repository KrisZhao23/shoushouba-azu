"""Select relevant current ledger decisions after native automatic retrieval."""
from collections import OrderedDict
import math
from pathlib import Path
import re

import numpy as np


def scoring_text(value):
    value = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"https?://[^\s)\]>，。]+", "", value)
    return re.sub(r"(?<![\w#])#[\w-]+", "", value).strip()


def decision_views(row):
    body = re.sub(r"^\s*(?:[-*+]\s+|\d+[.)]\s*)?", "", scoring_text(row["text"]))
    own = re.match(r"^\*\*(.+?)\*\*", body)
    title = own.group(1).strip() if own else ""
    if own:
        body = body[own.end():].strip()
    sentences = [part.strip() for part in re.split(r"(?<=[。！？；;])\s*|(?<=\.)\s+|\n+", body) if part.strip()]
    first = sentences[0] if sentences else ""
    heading = (title or scoring_text(row["title"])).rstrip("。")
    return heading + "。" + "".join(sentences[:2]), title, first


def enumerated_decisions(query, views):
    """Recover distinct, explicitly named topics lost when a list gets one pair score."""
    if len(query) > 160 or not re.search(r"、|以及|和|与", query):
        return []
    # Only short lists, not free-form clauses or negated instructions.
    if re.search(r"[。；;！!\n]|(?:不要|排除|忽略|不含|不谈|除外|别查)", query):
        return []
    topics = re.split(r"、|以及|和|与", query.strip(" ？?"))
    if not 2 <= len(topics) <= 6:
        return []
    topics[0] = re.sub(r"^(?:请问|关于|想问下|请查一下|请查|帮我查下)\s*", "", topics[0])
    topics[-1] = re.split(r"[，,]|(?:这次|分别|之前|各自|现在|都|怎么|怎样|如何|有何|是什么|是否|能否)", topics[-1], 1)[0]
    found = []
    for part in topics:
        part = part.strip(" 《》“”「」")
        if not re.fullmatch(r"[\w +.-]{2,20}", part):
            continue
        word = re.compile(r"(?<![a-zA-Z0-9_])" + re.escape(part) + r"(?![a-zA-Z0-9_])", re.I | re.ASCII)
        hits = [i for i, (_, title, _) in enumerate(views) if word.search(title)]
        if not hits and len(part) >= 4:
            hits = [i for i, (_, _, first) in enumerate(views) if word.search(first)]
        if len(hits) == 1 and hits[0] not in found:
            found.append(hits[0])
    return found if len(found) > 1 else []


class ScopeReranker:
    """One instance per project's worker. Only document views are cached."""

    def __init__(self, directory):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        directory = Path(directory).resolve(strict=True)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.model = ort.InferenceSession(str(directory / "model_int8.onnx"), options,
                                          providers=["CPUExecutionProvider"])
        self.input_names = {node.name for node in self.model.get_inputs()}
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)
        self.view_vectors = OrderedDict()

    def logit(self, query, focus):
        tokens = self.tokenizer.encode(query, focus)
        arrays = {"input_ids": tokens.ids, "attention_mask": tokens.attention_mask,
                  "token_type_ids": tokens.type_ids}
        feed = {name: np.asarray([arrays[name]], dtype=np.int64) for name in self.input_names}
        value = float(self.model.run(None, feed)[0].item())
        if not math.isfinite(value):
            raise ValueError("Invalid local reranker score")
        return value

    async def _source_vector(self, text, embed):
        if text not in self.view_vectors:
            vector = await embed(text)
            if not vector:
                raise ValueError("Could not embed the current decision")
            vector = np.asarray(vector, dtype=np.float32)
            self.view_vectors[text] = vector / max(float(np.linalg.norm(vector)), 1e-12)
            if len(self.view_vectors) > 256:
                self.view_vectors.popitem(last=False)
        self.view_vectors.move_to_end(text)
        return self.view_vectors[text]

    async def select(self, query, rows, embed, threshold):
        query = scoring_text(query)
        if not rows or not query:
            return []
        views = [decision_views(row) for row in rows]
        named_topics = enumerated_decisions(query, views)
        if named_topics:
            return [rows[i] for i in named_topics]
        if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_+.-]+", query):
            identifier = re.compile(r"(?<![\w])" + re.escape(query) + r"(?![\w])", re.I | re.ASCII)
            named = [row for row, (_, title, first) in zip(rows, views)
                     if identifier.search(title) or identifier.search(first)]
            if named:
                return named
        ranked = sorted(((self.logit(query, focus), i) for i, (focus, _, _) in enumerate(views)),
                        key=lambda item: -item[0])
        if ranked[0][0] >= 0:
            selected = [rows[ranked[0][1]]]
            for score, i in ranked[1:]:
                if score < 0:
                    break
                first = views[i][2]
                if first and (score + self.logit(query, first)) / 2 >= 3.0:
                    selected.append(rows[i])
            return selected
        # A paraphrase can get a low pair score. Require independent support
        # from the paragraph's own heading and its first decision sentence.
        explicit = [(i, title, first) for i, (_, title, first) in enumerate(views) if title and first]
        if not explicit:
            return []
        query_vector = await embed(query)
        if not query_vector:
            raise ValueError("Could not embed the query")
        q = np.asarray(query_vector, dtype=np.float32)
        q /= max(float(np.linalg.norm(q)), 1e-12)
        best, support = None, -1.0
        for i, title, first in explicit:
            head = float(q @ await self._source_vector(title, embed))
            if head < threshold:
                continue
            both = min(head, float(q @ await self._source_vector(first, embed)))
            if both >= threshold and both > support:
                best, support = i, both
        return [rows[best]] if best is not None else []
