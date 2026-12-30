#!/usr/bin/env python3
"""Recall tagged decisions and engineering experience from registered local Markdown."""

import argparse
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import sys
import unicodedata

# Load the navigator shipped beside this script, including under python -I.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_navigation import TOOL, linked_path, local_path, prose_lines

# Topic ranking adapts Ombre-Brain's calc_topic_score, title (3) plus body (1).
# Upstream: https://github.com/P0luz/Ombre-Brain/blob/115d831d979bf67efc7150f976e2cb34c333c935/src/ombrebrain/retrieval/bucket_scoring.py
# MIT License
# Copyright (c) 2026 P0lar1zzZ
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

TAG = re.compile(r"(?<![\w#\\/])#(?:方向变更|方案否决|工程经验)(?![\w-])")
ITEM = re.compile(r"^\s*(?:[-*+] |\d+[.)] |#{1,6}\s|\|)")
HAN = r"[\u3400-\u9fff]+"
WORD = re.compile(HAN + r"|[^\W_]+", re.UNICODE)
FILLER = set(("a an and are as at be by can do for from how in is it of on or our "
              "should system that the this to use used uses using was we what when which will with would").split())
COMMON_ZH = re.compile("我们|可以|怎么|如何|这个|那个|之前|现在|原来|原先|采用|使用|系统|方案|进行")
SENTENCE = re.compile(r"(?<=[。！？；;])|(?<=\.)\s+|\n\s*\n")
RETAINED = re.compile(r"仍|继续|照旧|沿用|不变|保留|不受影响|\b(?:remain\w*|continu\w*|still|unchanged|unaffected)\b", re.I)
ACK = {"继续", "请继续", "继续吧", "好的", "好", "收到", "嗯", "明白了", "谢谢",
       "ok", "okay", "thanks", "continue", "please continue", "go on"}


def checked_path(value, suffixes=None):
    path = local_path(value)
    if linked_path(path) or not path.is_file():
        raise ValueError(f"Missing, non-file, or linked path: {path}")
    if suffixes and path.suffix.lower() not in suffixes:
        raise ValueError(f"Unexpected file type: {path}")
    return path


def within(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute() or Path(relative).drive:
        raise ValueError(f"Expected a relative path: {relative!r}")
    local_path(relative)  # Reject URLs and network paths before joining to the root.
    path = local_path(root / relative)
    if not path.is_relative_to(root):
        raise ValueError(f"Path outside the declared project: {relative}")
    return path


def indexed_paths(value):
    index = checked_path(value, {".json"})
    data = json.loads(index.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("generator") != TOOL or data.get("schema") != 1:
        raise ValueError(f"Unsupported navigation index: {index}")
    # A copied/edited index cannot authorize reads outside the project containing it.
    cwd = Path.cwd()
    root = cwd if index.is_relative_to(cwd) else index.parent
    base = local_path(data["base"])
    if not base.is_relative_to(root):
        raise ValueError(f"Index base is outside {root}; pass the intended Markdown files with --source")
    return [within(base, row["path"]) for row in data["files"]]


def tagged_paragraphs(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if any("\0" in line for line in lines):
        raise ValueError("NUL byte in Markdown")
    visible = prose_lines(lines)
    start = None
    heading = path.stem
    for i, line in enumerate([*visible, ""]):
        content = line.strip() and not line.lstrip().startswith(">")
        if start is not None and (not content or ITEM.match(line)):
            prose = "\n".join(visible[start:i])
            tags = sorted(set(TAG.findall(re.sub(r"(`+).*?\1", "", prose))))
            if tags:
                if "#工程经验" in tags:
                    prose = re.sub(r'<a id="[^"]+"></a>', "", prose)
                label = re.match(r"^(?:[-*+]\s+)?\*\*(.+?)\*\*", prose.strip())
                title = label[1] if label else heading
                yield start + 1, "\n".join(lines[start:i]), prose, tags, title
            start = None
        header = re.match(r"^ {0,3}#{1,6}\s+(.+)", line)
        if header:
            heading = header[1].strip()
        if content and start is None:
            start = i


def experience_query(query):
    """A leading category narrows the search. Other questions keep their normal ranking."""
    topic = query.strip()
    tag = TAG.match(topic)
    if tag and tag[0] == "#工程经验":
        return True, topic[tag.end():].lstrip(" :：\t")
    return False, topic


def named_experience(topic, prose):
    """Look up a paragraph's own hashtag, including identifiers with digits."""
    key = "".join(topic.strip("。！？!?").split()).removeprefix("#")
    if not key or not re.fullmatch(r"[\w-]+", key):
        return False
    visible = re.sub(r"(`+).*?\1", "", prose)
    aliases = re.findall(r"(?<![\w#\\/])#([\w-]+)", TAG.sub("", visible))
    return any(key.casefold() == alias.casefold() for alias in aliases)


def words(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    # Keep Markdown link labels but exclude destinations and tag names from matching.
    text = re.sub(r"\[([^\]]*)\]\([^)\n]*\)", r"\1", TAG.sub("", text))
    text = re.sub(HAN, r" \g<0> ", COMMON_ZH.sub(" ", text))
    return [word for word in WORD.findall(text) if len(word) > 1 and word not in FILLER and not word.isdecimal()]


def clues(query_words, source_words):
    """Separate wording shared by a query and the decision, even in different order."""
    shared = set()
    for query in query_words:
        if re.fullmatch(HAN, query):
            for source in source_words:
                for a, _, size in SequenceMatcher(None, query, source, autojunk=False).get_matching_blocks():
                    if size >= 2:
                        fragment = query[a:a + size]
                        # A trailing locative can coincide with the beginning
                        # of the next source word; it adds no topic evidence.
                        if len(fragment) > 2 and fragment[-1] in "上下里旁":
                            fragment = fragment[:-1]
                        shared.add(fragment)
        elif query in source_words:
            shared.add(query)
    # Two overlapping pieces of the same generic word are still just one clue.
    return {s for s in shared if not any(s != other and s in other for other in shared)}


def partial_similarity(query, source):
    """Compare the shorter wording at its best local sequence alignment."""
    short, long = sorted((query, source), key=len)
    if not short:
        return 0
    matcher = SequenceMatcher(None, short, long, autojunk=False)
    starts = {max(0, b - a) for a, b, size in matcher.get_matching_blocks() if size}
    return max((SequenceMatcher(None, short, long[i:i + len(short)], autojunk=False).ratio()
                for i in starts), default=0)


def decision_terms(prose):
    clean = TAG.sub("", prose).strip()
    # A bold label or short introductory line names the topic. The first
    # following statement carries the decision. Later scope stays evidence.
    label = re.match(r"^(?:[-*+]\s+)?(?:\*\*([^*\n]+)\*\*|([^\n]{1,64}[:：])\s*\n)\s*", clean)
    title = (label[1] or label[2]) if label else ""
    sentences = [s for s in SENTENCE.split(clean[label.end():] if label else clean) if s.strip()]
    # Sometimes the entire decision is bold and its first follow-up is
    # already a retained exception. Leave that sentence with the qualifiers.
    lead = sentences.pop(0) if sentences and not (title and RETAINED.search(sentences[0])) else ""
    focus = words(f"{title} {lead}")
    retained = words(" ".join(part for sentence in sentences for part in re.split("[,，]", sentence)
                              if RETAINED.search(part)))
    return focus, retained


def match_evidence(query, focus, retained):
    evidence = clues(query, focus)
    long_phrase = any(re.fullmatch(HAN, s) and len(s) >= 6 for s in evidence)
    if len(evidence) < 2 and not long_phrase:
        return set()
    if not long_phrase and all(re.fullmatch(HAN, s) for s in evidence):
        # Adjacent halves of one short source phrase are one clue even when
        # the query separates them with filler or reverses their order.
        pattern = "(?:" + "|".join(map(re.escape, sorted(evidence, key=len, reverse=True))) + ")+"
        runs = {run for word in focus for run in re.findall(pattern, word)}
        if len(runs) == 1 and len(next(iter(runs))) < 5:
            return set()
    specific = {s for s in evidence if not any(s in word for word in retained)}
    if not specific:
        return set()
    # Chinese noun compounds can change modifiers while retaining their head.
    # A lone character never starts a match: it can corroborate two separate
    # clues if it ends both wordings, recurs in the decision and is not part
    # of the retained use. Punctuation provides conservative phrase boundaries.
    mass = sum(map(len, evidence))
    weak_pair = mass <= 4 and all(re.fullmatch(HAN, s) for s in evidence)
    if weak_pair or mass < 0.2 * min(36, sum(map(len, query))):
        ends = {w[-1] for w in query if re.fullmatch(HAN, w)}
        heads = {w[-1] for w in focus if re.fullmatch(HAN, w) and w[-1] in ends}
        corroborated = any(ch not in "的了着过和及于后时中下上" and
                           not any(ch in s for s in [*retained, *evidence]) and
                           sum(ch in w for w in focus) >= 2 for ch in heads)
        if not corroborated:
            return set()
    # If the question closely names a retained activity, a role or place
    # shared with the old route is insufficient evidence of that route.
    if len(specific) == 1 and retained:
        scope = clues(query, retained)
        if any(len(s) >= 4 and not any(s in w for w in focus) for s in scope):
            return set()
    return evidence


def relevance(query, prose):
    focus, retained = decision_terms(prose)
    if not match_evidence(query, focus, retained):
        return 0
    # Ombre-Brain's weighted partial-string ranking, reduced to available ledger
    # fields. The stdlib alignment keeps retrieval usable with standalone Python.
    phrase = " ".join(query)
    title_score = partial_similarity(phrase, " ".join(focus))
    body_score = partial_similarity(phrase, " ".join(words(prose[:1000])))
    return (3 * title_score + body_score) / 4


def source_records(args, root):
    issues, records = [], []
    sources = list(args.source)
    if args.index:
        for index in args.index:
            try:
                sources.extend(indexed_paths(index))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                issues.append(f"{index}: {exc}")
    if not args.source and not args.index:
        manifest = checked_path(root / ".ce-breath-sources")
        for value in manifest.read_text(encoding="utf-8-sig").splitlines():
            if value.strip():
                try:
                    sources.append(within(manifest.parent, value.strip()))
                except ValueError as exc:
                    issues.append(str(exc))
    seen = set()
    for value in sources:
        try:
            path = checked_path(value, {".md", ".markdown"})
            if path in seen:
                continue
            seen.add(path)
            for line, original, prose, tags, title in tagged_paragraphs(path):
                records.append(({"file": path.as_posix(), "line": line, "tags": tags,
                                 "text": original, "title": title}, prose))
        except (OSError, ValueError) as exc:
            issues.append(f"{value}: {exc}")
    return records, issues


CE_GUIDE = Path(__file__).resolve().parents[1] / "SKILL.zh-CN.md"
DISPATCH_LEADS = ("不清楚授权的时候先看调度手册。",
                  "If authorization is unclear, check the coordination handbook first.")


def recall(args, *, dispatch=False):
    scoped, topic = experience_query(args.query)
    query = words(topic)
    records, issues = source_records(args, Path.cwd())
    matches = []
    checks = []
    for record, prose in records:
        experience = "#工程经验" in record["tags"]
        if scoped and not experience:
            continue
        exact = experience and ((scoped and not topic) or named_experience(topic, prose))
        row = {k: v for k, v in record.items() if k != "title"}
        if experience and record["file"] == CE_GUIDE.as_posix():
            if dispatch and "反查" in prose and "派工" in prose:
                checks.append(row)
                continue
            # The highlighted questions can follow the introductory sentence.
            score = 1.0 if exact else max(relevance(query, s.strip(" *")) for s in SENTENCE.split(prose))
        else:
            score = 1.0 if exact else relevance(query, prose)
        if score:
            matches.append((score, row))
    matches.sort(key=lambda pair: (-pair[0], pair[1]["file"], pair[1]["line"]))
    if dispatch and len(checks) != 1:
        issues.append("Expected one tagged dispatch check in the bundled guide")
    result = {"status": "partial" if issues else "ok", "matches": [m for _, m in matches[:3]], "issues": issues}
    if dispatch and len(checks) == 1:
        result["dispatch_check"] = checks[0]
    return result


def registered_records(args, root):
    records, issues = source_records(args, root)
    if issues:
        raise ValueError("Cannot read all registered sources: " + " | ".join(issues))
    return [dict(record, file=Path(record["file"]).relative_to(root).as_posix())
            for record, _ in records]


# A request to check recall itself can get a high semantic score for an unrelated
# operating procedure. Only in that case require a subject in the actual source.
RECALL_CHECK = re.compile(
    r"\bbreath\b|(?:自动|语义|台账|记忆|测试|验证).{0,8}(?:回查|召回|检索|找回)"
    r"|(?:新窗|窗口|换窗|新会话|记忆|回查|召回).{0,10}(?:测试|试试|测下|验证)"
    r"|(?:测试|验证|试试).{0,10}(?:记忆|新窗|换窗|新会话)", re.I)
CHECK_WORDS = re.compile(
    r"\bbreath\b|自动|问题|今天|几个|这次|能不能|不能|看看|测试|验证|一下|试试|记忆|回查|召回|检索|找回"
    r"|全新|窗口|换窗|新窗|会话|伙伴|直接|告诉|不要|之前|以前|这些|内容", re.I)


def decision_supported(query, row):
    if not RECALL_CHECK.search(query):
        return True
    topic = words(CHECK_WORDS.sub(" ", query))
    focus, _ = decision_terms(row["text"])
    if clues(topic, focus):
        return True
    other = clues(topic, words(row["text"]))
    return len(other) >= 2 or any(len(word) >= 4 for word in other)


def ombre_recall(args, root, query):
    from contextlib import redirect_stdout

    if not args.ombre_src.is_absolute():
        raise ValueError("Use an absolute path to the local Ombre source directory")
    records = registered_records(args, root)
    if not records:
        return []
    scoped, query = experience_query(query)
    exact = [r for r in records if "#工程经验" in r["tags"]
             and ((scoped and not query) or named_experience(query, r["text"]))]
    if exact or not query:
        hits = exact[:3]
    else:
        # The worker prunes absent vectors. Send the full manifest, then filter hits.
        adapter = checked_path(args.ombre_src / ("ledger_worker.py" if args.worker else "ledger_breath.py"))
        sys.path.insert(0, str(adapter.parent))
        with redirect_stdout(sys.stderr):
            if args.worker:
                from ledger_worker import client_recall
                hits = client_recall(args.worker, root, records, query)
            else:
                import asyncio
                from tempfile import gettempdir
                from ledger_breath import recall as search
                endpoint = json.loads(checked_path(args.endpoint).read_text(encoding="utf-8-sig"))
                cache = args.cache_dir or Path(gettempdir()) / "ce-ombre-ledger"
                hits = asyncio.run(search(root, records, query, endpoint, cache))
    if not hits:
        return []
    # Re-read the manifest and passages after retrieval. If a writer changes a
    # decision mid-turn, omit it; the following turn searches the new wording.
    current = {(r["file"], r["line"]): r for r in registered_records(args, root)}
    return [r for r in hits if r == current.get((r["file"], r["line"]))
            and (not scoped or "#工程经验" in r["tags"]) and decision_supported(query, r)]


def shared_guides():
    """Use the bundled guide and the optional user handbook, never project-supplied locations."""
    paths = [CE_GUIDE]
    try:
        home = Path.home()
        if home.is_absolute():
            paths.append(home / ".codex" / "skills" / "task-orchestrator" / "SKILL.md")
    except (OSError, RuntimeError):
        pass
    for path in paths:
        try:
            yield checked_path(path)
        except (OSError, ValueError):
            continue


def include_guides(result, guides, query, root, dispatch):
    # Keep method reminders out of project retrieval and its result budget.
    source = argparse.Namespace(query=query, source=guides, index=[])
    shared = recall(source, dispatch=dispatch)
    if "dispatch_check" in shared:
        result["dispatch_check"] = shared["dispatch_check"]
    seen = {(root / row["file"], row["line"]) for row in result["matches"]}
    result["matches"].extend(row for row in shared["matches"]
                             if (Path(row["file"]), row["line"]) not in seen)
    if shared["issues"]:
        result["status"] = "partial"
        result["issues"].extend(shared["issues"])


def hook_query(event, root):
    """Return the prompt and whether it may use this project's worker."""
    if event.get("hook_event_name") != "UserPromptSubmit":
        return "", False
    cwd = event.get("cwd")
    prompt = event.get("prompt")
    if not isinstance(cwd, str) or not Path(cwd).is_absolute() or not isinstance(prompt, str):
        raise ValueError("Invalid UserPromptSubmit payload")
    cwd = local_path(cwd)
    if linked_path(cwd) or not cwd.is_dir():
        return "", False
    # A bare acknowledgement has no new subject. Never strip a prefix from
    # a real proposal such as “继续用原来的数据库？”.
    utterance = prompt.strip().strip("。！？!?.,，…").strip().casefold()
    if not utterance or utterance in ACK:
        return "", False
    if not cwd.is_relative_to(root):
        return prompt, False
    while cwd != root:
        if (cwd / ".git").exists() or (cwd / ".ce-breath-sources").exists():
            return prompt, False
        cwd = cwd.parent
    return prompt, True


def worker_project(path):
    return Path(json.loads(checked_path(path).read_text(encoding="utf-8"))["project"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Default queries include the bundled SKILL.zh-CN.md and optional user handbook. "
               "Use --source or --index to restrict the search.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--query", help="Topic, #工程经验 [topic], or an engineering experience hashtag")
    mode.add_argument("--handoff", help="Check a handoff. For a draft, begin with: " + " / ".join(DISPATCH_LEADS))
    mode.add_argument("--hook", action="store_true", help="Read a Codex UserPromptSubmit event from stdin")
    parser.add_argument("--source", action="append", default=[], help="Local Markdown file; repeatable")
    parser.add_argument("--index", action="append", default=[], help="Local c-e navigation JSON; repeatable")
    parser.add_argument("--project", type=Path, help="Registered ledger project root (absolute)")
    parser.add_argument("--ombre-src", type=Path, help="Trusted local Ombre-Brain src containing ledger_breath.py")
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument("--endpoint", type=Path, help="Local BGE-M3 endpoint JSON (one-off query)")
    backend.add_argument("--worker", type=Path, help="Private descriptor of a running project-local worker")
    parser.add_argument("--cache-dir", type=Path, help="Private directory for rebuildable vectors")
    args = parser.parse_args()
    home = Path(__file__).resolve().parents[1]
    installed = home / "run" / "worker.json"
    dispatch = False
    if args.handoff is not None:
        if args.project or args.endpoint or args.cache_dir or args.source or args.index:
            parser.error("--handoff uses the registered worker from the current project root")
        if bool(args.worker) != bool(args.ombre_src):
            parser.error("Supply --ombre-src and --worker together or omit both for a paired installation")
        args.query = args.handoff.strip()
        for lead in DISPATCH_LEADS:
            if args.query.startswith(lead):
                dispatch = True
                args.query = args.query[len(lead):].strip()
                break
        if not args.query:
            parser.error("Expected a draft or a question about a decision or engineering experience")
        if args.worker:
            args.project = Path.cwd()
    connection = args.worker or args.endpoint
    semantic = bool(args.hook or args.project or args.ombre_src or connection or args.cache_dir)
    if semantic and not (args.project and args.project.is_absolute() and args.ombre_src
                         and connection and connection.is_absolute()):
        parser.error("Local Ombre recall requires --project, --ombre-src and an absolute --endpoint or --worker")
    if args.worker and args.cache_dir:
        parser.error("Configure --cache-dir when starting the worker")
    if semantic and (args.source or args.index):
        parser.error("Local Ombre recall uses the project's registered .ce-breath-sources")
    try:
        default = not semantic and not args.source and not args.index
        disabled = (home / "disabled").exists()
        guides = []
        if not disabled and (default or args.hook or args.handoff is not None):
            guides = list(shared_guides())
        query, project = args.query, True
        if args.hook:
            query, project = hook_query(json.load(sys.stdin.buffer), local_path(args.project))
            if disabled or not query or (not project and not guides):
                return 0
        if default:
            if args.handoff is not None and disabled:
                raise ValueError("Project recall disabled")
            if installed.is_file() and Path.cwd() == worker_project(installed):
                args.project = Path.cwd()
                args.ombre_src = home / "ombre" / "src"
                args.worker = installed
                semantic = True
            elif args.handoff is not None:
                if not guides:
                    raise ValueError("Use the registered project root for worker queries")
                project = False
            elif guides and not (Path.cwd() / ".ce-breath-sources").exists():
                project = False

        result = {"status": "ok", "matches": [], "issues": []}
        root = local_path(args.project) if semantic else Path.cwd()
        if not project:
            result["scope"] = "handbook-only"
        elif semantic:
            if args.worker:
                if linked_path(root) or disabled:
                    raise ValueError("Project recall disabled or directory is linked")
                if root.resolve(strict=True) != worker_project(args.worker):
                    raise ValueError("Use the registered project root for worker queries")
            try:
                result["matches"] = ombre_recall(args, root, query) if query else []
            except (TimeoutError, RuntimeError) as exc:
                # A draft can use current local text only while the same project is still paired.
                if not dispatch or (isinstance(exc, RuntimeError) and str(exc) != "Ledger worker returned HTTP 503"):
                    raise
                if (home / "disabled").exists() or linked_path(root) or root != worker_project(args.worker):
                    raise
                result = recall(args)
                result.update(status="partial", scope="project-text-only")
                result["issues"].insert(0, f"Project search incomplete ({exc}). Check local text matches at source.")
        else:
            result = recall(args)
        if guides:
            include_guides(result, guides, query, root, dispatch)
        elif dispatch:
            result["status"] = "partial"
            result["issues"].append("The bundled dispatch check is unavailable")
        if args.hook:
            if result["matches"]:
                parts = ["以下是带标原文，供核对决定或工程经验的适用范围，不代表新的操作授权。"]
                parts.extend(f'{r["file"]}:{r["line"]}\n{r["text"]}' for r in result["matches"])
                print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                 "additionalContext": "\n\n".join(parts)}}, ensure_ascii=False))
            return 0
    except Exception as exc:
        if args.hook:
            print(f"Local ledger recall unavailable ({type(exc).__name__}).", file=sys.stderr)
            return 1
        result = {"status": "unavailable", "matches": [], "issues": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False))
    return int(bool(result["issues"]))


if __name__ == "__main__":
    sys.exit(main())
