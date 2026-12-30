# Project ledgers, timelines, and understanding others can continue from

[English](03-ledger-and-timeline.md) | [简体中文](03-ledger-and-timeline.zh-CN.md)

Maintain existing records as needed so readers can understand the current system and locate the turning point where reasoning or an approach went wrong. Records are not activity logs; do not create another file when the existing material suffices.

Research influences, authors, and licenses are in the [case and source notes](06-case-evidence.md#source-licenses). This repository's starters are organized separately; they do not include upstream projects' original ledgers or business records.

## 1. Put information where readers need it

| What needs to be understood? | What to record |
|---|---|
| How the current system works | Goals, responsibilities, cooperation, states and constraints, implementation entry points |
| Why a choice was made or changed | Key judgment, evidence that changed it, correction, and necessary evidence references |
| What needs doing now | Brief pending item: owner, next action, check time or trigger |
| How far a conclusion can be trusted | Actual source, applicable object, verification result, and unknowns |

Maintain each fact where it belongs: exact file identities in the original manifest and runtime evidence in the original output. Other records retain only their role's conclusions, necessary boundaries, and references, without repeating the implementation history. References must identify the applicable object and be readable by the recipient. If the recipient has no stable readable source for the output, first preserve enough original evidence to verify the result once in an existing record or evidence location, then reference that copy. These purposes may share existing files; no new manifest or document is mandatory.

## 2. Identify the project, create an entry point when needed, and bind it to the working context

A ledger belongs to a project maintained over time. New requests, contributors, conversations, test copies, or moves within that project use its existing entry point; copies state their baseline and differences. Consider a separate project only when its goal, boundaries, and maintenance responsibility are genuinely independent.

Check the designated entry point first, then relevant READMEs, descriptions, and references as needed. Reuse materials that already explain the whole and provide navigation. An inaccessible entry, insufficient permission, or conflicting entry points calls for checking accessible sources, then specific clarification if needed; it is not a reason to create a parallel ledger. Do not search the whole machine or repeatedly request known paths.

When an entry point is genuinely absent, continuity is needed, and writing is authorized, create a minimal truthful record, optionally named `PROJECT-LEDGER.md`. Include goals and scope, main cooperation, valid constraints, implementation entry points, necessary unknowns, and the pending-work location. State when implementation is absent; do not invent symbols or reconstruct unsupported history. Temporary questions do not automatically need a ledger; read-only investigations may still produce findings worth recording within authorization.

Designate one current engineering knowledge entry point per project, expanding it internally as needed. Explain shared platform capabilities where they belong and reference them elsewhere. The entry must explain the whole, not merely list files or require all history to be read first.

Register scope, ledger location, and the path base in an authorized working entry point that will actually be read. Creation, registration, and actual reading are separate facts; a trigger hidden inside an unread Skill does not establish adoption. Ledger-writing permission does not authorize changing AGENTS, startup rules, or permissions. When writing is restricted, identify the proposed content and location without claiming completion. See section 3 of [usage and evaluation](05-usage-and-evaluation.md) for loading checks.

<a id="implementation-map"></a>
## 3. Connect explanations to implementation and cooperation

For existing projects, fill gaps within the actual work scope and identify what remains unknown; do not make documentation of the whole repository a prerequisite for the current action.

The project ledger or existing explanations it links must document each distinct responsibility and behavior that crosses boundaries in writing.

Starting from a user requirement, a reported problem, or an observable symptom, readers should be able to locate the implementation responsible for the behavior and the point that actually determines the outcome. Where outcomes differ, explain the branch conditions, the facts they depend on, and the sources of those facts.

Use names that reflect the requirements and behavior in explanations and references so a newcomer can find the relevant implementation without knowing internal technical names. Link directly to sufficient existing explanations. There is no need for a separate keyword index or a duplicate description of the implementation.

Organize by module, key function/interface, or end-to-end behavior so readers can find:

| Content | What must be explained |
|---|---|
| Implementation location | The actual file and function, class, interface, or registration symbol, and the key point that determines the behavior. Include line ranges and the corresponding snapshot when useful. Line numbers alone cannot identify an implementation. |
| Purpose summary | Why this part exists, what it receives and produces, and the responsibility it owns. |
| Dependencies and coupling | Who supplies the facts, who determines the outcome, who uses it, and who owns, reads, and writes shared state. Explain relevant constraints, required ordering, and which existing capabilities or users rely on this behavior continuing to hold. |
| Connections | How the parts actually connect, where data is translated, where conditions are evaluated, who guarantees each contract, and where side effects occur. Explain the direction of calls, the flow of information, and the allocation of responsibility separately when they differ. |
| Change and verification | Which changes in facts affect which consumers or constraints, including relevant dependencies beyond direct calls. Explain what must remain intact, where to find relevant tests, what their key assertions or actual evidence establish, and what remains unverified. |

Document hidden dependencies that actually exist and are relevant to the current work, including environment or current-user reads, global or shared mutable state, import side effects, initialization/call ordering, and transaction or resource lifecycles. Name the objects and relationships rather than merely listing technologies; an unexamined relationship cannot be described as "no dependency."

A small project may cover this in one paragraph; related helpers may share an explanation rather than requiring a record per function or line. Link sufficient existing code comments or design notes. In a large project, explain overall relationships at the entry point and link the relevant details.

To judge whether the explanation is sufficient, consider someone who took no part in the original discussion. Starting from the current requirement or symptom, can they use the existing ledger, relevant source code, and accessible evidence to explain where the behavior is determined, which facts it depends on, who a change would affect, which constraints must hold, how to verify the outcome, and which conclusions remain uncertain?

Stop expanding once the reader can continue the current work. When actual use reveals a gap in navigation, fill it where the explanation belongs. Document length, link counts, and coverage of every function do not establish sufficiency.

## 4. Distinguish kinds of claims

Separate proposals, accepted agreements, actual observations, runtime evidence, and unknowns. Acceptance needs content, scope, and a basis; silence is not acceptance, and design acceptance is not execution authorization. Visible source is not proof of execution. State implementation, verification, and effect in the environment separately.

When a ledger records a confirmed target behavior, make its meaning, scope, applicable conditions, and constraints that must remain intact clear to the next person. If the implementation still differs from the target, explain the nature of the difference and the known basis for that assessment.

Use the confirmed target and the explicit task at hand to examine the actual implementation and its consumers. Identify what needs to change, what already meets the target, and what must remain intact. The current valid target and implementation can support this judgment even without the original discussion or a prior ledger revision. A discrepancy alone establishes neither intent to change nor authorization to act.

The person doing the work should resolve engineering questions using the existing implementation, contracts, and valid agreements wherever possible. If an unresolved question would change the meaning, scope, or material outcome of the target, seek confirmation before carrying out the affected part.

Derive acceptance criteria from the confirmed target and the behavior that must remain intact. When changing the implementation and related tests, explain how verification would reveal a missed target or a regression. Agreement among an implementation, tests, and documentation revised together is insufficient on its own to prove that the target has been met.

Unrecorded does not mean risk-free. When historical details are missing, do not present current diagnostics as facts from that time; leave unrecoverable details unknown.

## 5. Keep only turning points worth revisiting

A timeline helps locate where reasoning or an approach failed: the earlier judgment, the fact that changed it, the correction, and its evidence. Keep only brief causal explanations useful for future understanding, diagnosis, or avoiding recurrence. Routine operations, repeated discussion, and every progress update do not belong in long-term history.

For example: "Service availability was treated as user access; account-filter evidence disproved that judgment; verification now uses the current account's actual entry point. Evidence: <reference>." This locates the error without retaining the entire incorrect plan.

Write each turning point once, within the relevant behavior or task if appropriate. The project ledger needs only those that affect overall understanding.

<a id="recall-decisions"></a>

When writing a correction, ask “What had we already chosen, and which part of that decision did we just reverse?” If a chosen direction changes, add `#方向变更` to the decision paragraph. If a previously adopted or scheduled approach is explicitly withdrawn, use `#方案否决`. Keep its scope and any recorded reason there. Name the phase if the decision applies only to that phase. Initial choices and delivery receipts need no tag. There is no need to go back through the ledger to add tags.

When a proposed step depends on an assumption the current material leaves open, look up the object and action together. From a configured project root, run `python -B <skill>/scripts/breath.py --query "object and proposed action"`. Read the returned paragraph to judge whether its scope fits. A shared word alone is too little to go on. An empty result leaves the question open.

The optional project-root file `.ce-breath-sources` lists one relative ledger path per line. To select sources directly, pass `--source FILE` (repeatable) or `--index NAV_JSON` for an existing navigation index.

Mark a reusable engineering lesson with `#工程经验` in its original paragraph. Default queries, handoffs and enabled prompt hooks also search tagged paragraphs locally in the [bundled Chinese guide](../SKILL.zh-CN.md) and the optional user handbook at `~/.codex/skills/task-orchestrator/SKILL.md`. The Chinese copy supplies the shared passage once for both languages. Explicit `--source` and `--index` searches stay within the selected sources.

Before assigning work, the coordinator explicitly runs [breath](../scripts/breath.py) from the project root. Keep the opening sentence and replace the fictional example with a sanitized draft. Only the remaining text goes to project search. The guide's original review prompt appears separately as `dispatch_check`. Ordinary user prompts do not trigger this step.

```text
python -B "<skill>/scripts/breath.py" --handoff "If authorization is unclear, check the coordination handbook first. We plan to ship the glass negatives in blue trays. Check the packing requirements."
```

For a separately installed worker, also pass `--ombre-src "<ombre-checkout>/src" --worker "<private-dir>/worker.json"`. With no paired project, `scope=handbook-only` means only shared guides were searched. If a paired draft times out or receives HTTP 503, the client rechecks the pairing and disabled state before searching the current project's registered text. It reports `status=partial`, `scope=project-text-only`, the error and a nonzero exit code. Check the sources behind the `matches`. The method reminder alone cannot establish that the proposal meets project requirements.

For automatic recall, use an activated Python 3.11 environment and a pinned checkout of P0lar1zzZ’s Ombre-Brain.

```
git clone https://github.com/P0luz/Ombre-Brain.git
git -C Ombre-Brain checkout --detach 115d831d979bf67efc7150f976e2cb34c333c935
python -m pip install -r Ombre-Brain/requirements.txt
```

Copy `ledger_breath.py`, `ledger_worker.py` and `scope_reranker.py` from this release’s `integrations/ombre-brain/` into `Ombre-Brain/src/`. Keep the full upstream checkout, including the root `VERSION` and `config.example.yaml`. The adapter uses its hybrid search and automatic surfacing policy. [Adapter files and upstream MIT notice](https://github.com/KrisZhao23/shoushouba-azu/tree/main/integrations/ombre-brain)

Run a local BGE-M3 service with an OpenAI-compatible embeddings API. For example, with local Ollama running, download the model with `ollama pull bge-m3` and save `{"base_url":"http://127.0.0.1:11434/v1","model":"bge-m3","dimensions":1024}` in a private `endpoint.json`. For another local service, use the model ID it serves (for example `BAAI/bge-m3`) and add `api_key` if required. The worker checks the 1,024 dimensions on startup. If the first model load times out, send a local embedding request to warm it and then start the worker again. [Ollama BGE-M3](https://ollama.com/library/bge-m3) · [Local API](https://docs.ollama.com/api/openai-compatibility)

Register the relative ledger paths in the project’s `.ce-breath-sources`. Use absolute paths in the two commands below. Run the first in a separate terminal, with the cache and descriptor in a private user directory. Register the second command for the project’s `UserPromptSubmit` event and approve it in the host.

```text
"<python-with-ombre-dependencies>" -X utf8 "<ombre-checkout>/src/ledger_worker.py" serve --project "<project>" --endpoint "<endpoint.json>" --cache-dir "<cache>" --descriptor "<private-dir>/worker.json"
"<python>" -I -X utf8 "<skill>/scripts/breath.py" --hook --project "<project>" --ombre-src "<ombre-checkout>/src" --worker "<private-dir>/worker.json"
```

In a linked Git worktree, check the hook list in that worktree before approving the command. If the host does not load a worktree-local hook file, register the command through a plugin enabled only in that worktree. Check a sibling checkout too if it shares the same repository.

If similar wording recalls a different activity, try the optional local reranker. In the worker environment run `python -m pip install onnxruntime tokenizers`. Download both pinned model files into one directory, keeping the filenames, and add `--reranker-dir "<model-directory>"` to the worker command. Try a familiar decision expressed differently and a separate activity that uses the same words. The filter can miss relevant passages, especially when a message asks about two things at once. [model_int8.onnx](https://huggingface.co/Xenova/bge-reranker-base/resolve/280bcc27a84e0b898c251e06fddb25171bd9b101/onnx/model_int8.onnx) · [tokenizer.json](https://huggingface.co/Xenova/bge-reranker-base/resolve/280bcc27a84e0b898c251e06fddb25171bd9b101/tokenizer.json)

Each turn searches the current message against the tagged passages in the registered ledgers. A match returns the current file, line and original passage. A bare acknowledgement such as “continue” passes through silently. Edits and tag removals take effect on the next lookup. To inspect a result, replace `--hook` with `--query "object and proposed action"`. To stop the worker, run `ledger_worker.py stop --descriptor "<private-dir>/worker.json"` with the same Python.

## 6. Record only the time detail needed to locate events

Distinguish occurrence, recording, implementation, or verification times when relevant. Do not give a completion time to something that has not happened. Leave unknown dates or time zones unknown, or give a supported interval. Timestamps do not prove causation, and a later entry is not automatically more valid.

## 7. Correct the original explanation when a discrepancy appears

Distinguish incorrect or stale records, implementation that violates a valid agreement, and an accepted design not yet reflected in the record. Correct the current explanation directly using evidence rather than automatically deferring to code or old review, and notify those who actually depend on the claim.

<a id="frozen-audit-records"></a>
Preserve audit originals that the project explicitly requires to remain frozen, including what they meant at that time. Reference the existing batch's frozen manifest, plan, or original output as review evidence; do not use an evolving task report or shifting line numbers as the sole frozen basis. When you link to evidence, ask: “After the working file is replaced by the next revision, will someone following this link still see the revision I actually reviewed?” The current report may be shortened to valid current conclusions, new issues, and evidence links, retaining applicability, unverified items, and authorization boundaries. Assignments and acknowledgments reference these locations without copying process history.

If a verifiable, fixed copy of the reviewed original already exists, link directly to it. If an earlier review links only to an evolving report, update that link in the existing record to point to the original revision reviewed. Only when no copy exists, preserve the necessary reviewed original text once in the original batch and verify its original identity. Never substitute the current revision for old evidence. If recovery is impossible, state the gap rather than claiming the binding is restored; do not create a new snapshot for every record update.

Use one editable review report for the initial review and every re-review of the same issue within the same scope. Use the first line of the entire review document to identify the item under review, its current version, and its review status. If the document covers several items, list each item, version, and status on that line. When a changed item is resubmitted, mark only the affected scope “awaiting re-review”. Keep other applicable conclusions, including any block that still applies to the review as a whole. The original reviewer or their successor updates the conclusion after re-review and states the scope of any partial approval.
When adding a review reference, ask yourself, “Does this link answer what was reviewed then, or whether this revision is approved now? Can the reader tell from the link text?” Link pending items and handoffs to this report. Use its current conclusion for the corresponding object, version, and scope as the current review status. Link each conclusion to the originals reviewed for that revision. Preserve the original wording and meaning of frozen materials, and earlier judgments and reasons that still matter.
Only substantive changes to actual objects, behavior, risk, or a conclusion's applicability trigger scoped re-review under the existing review requirements;
merely shortening records or updating locations does not. When checking a hash, ask yourself, “Am I verifying the integrity of the entire frozen original, or checking whether the actual reviewed content has changed? What does this change affect, and does the original review conclusion still apply?”

Update locations after symbol moves, check affected consumers when meaning changes, and update applicability when scope changes. Delete disproved claims. For unresolved disputes, retain only the necessary evidence and open question, without presenting either side as settled fact.

<a id="record-updates"></a>
## 8. Maintenance triggers and current pending work

For a small task, record the change, result, and necessary evidence in its existing task or delivery record. When a decision is made, ask yourself, “What had we decided to do? What have we decided now? Where might someone go wrong if they follow the current ledger?” If the wording would lead them astray, correct it on the spot. If a missing detail would cause a mistake, add it where that work is described. If the passage is already accurate, use it as it stands. Apply the same judgment when responsibilities, dependencies, state meanings, or connecting contracts are added or changed. Update the corresponding verification conclusion and original-evidence references for the actual object and conditions. When later results change the conclusion, revise it in place rather than appending another account of how the results were obtained. Leave accurate entry-point links unchanged and do not create sections just to close a task.

For an action not yet issued, use “not executed”. Once the action has been issued, if its actual outcome cannot yet be confirmed, the executor records “issued, outcome unknown” in the original action record and checks the outcome before deciding whether to retry. For a confirmed failure, record what actually failed. If a successor has to search old records to identify a condition, file, or decision that affects the next action, put what they found in the passage where they need it.
When writing “reuse” or “unchanged”, ask yourself, “Which revision am I comparing against? Can the next person follow this reference directly to that revision and the basis I have already verified?” Put the identified comparison object, reasoning, and original-source link in the passage where they are needed. If understanding a relationship required tracing several materials, state that relationship and its source references beside the existing conclusion so the next person can reuse it.

Check the saved content. If saving reports an error, first establish which changes were written and which steps remain incomplete, and inspect the affected text and file ending before deciding what to do next. State restrictions or partial saves honestly.

Pending contains only the current arrangement: item, owner, next action, check time or trigger, and necessary record links. When the next action depends on an existing explanation, link the action itself to the section where work starts. Update a changed arrangement in place. The person responsible for the pending item removes it on completion. Retain still-valid system explanations and important unknowns. Do not copy full reports or retain old arrangements. Reuse an existing pending section in the ledger rather than creating another list. Waiting or deferred items need a reason and a resumption condition; renaming unfinished work does not complete it.

<a id="scoped-reading"></a>
**Required retention does not mean reading everything every time.** Read in layers according to the current question:

| Situation | Reading scope |
|---|---|
| First handoff or a new conversation | The project overview, current task checkpoint, and relevant implementation navigation; use these to locate the responsibility involved, without reading all detailed explanations and history. |
| Existing understanding still applies | The current change and affected explanations; reuse verified understanding instead of rereading to prove compliance. |
| Implementation or diagnosis | The affected part's purpose, dependencies, state, and connecting contracts, then relevant code, consumers, and evidence. Expand along specific relationships when impact crosses boundaries, accounts conflict, or important unknowns arise. |

For long documents, search headings, symbols, or task identifiers first and read the relevant sections. If output is truncated, narrow the scope rather than rereading the whole file. After context compaction, recover missing understanding through the current entry point and relevant explanations; do not reconstruct the whole repository by default or assume that having read something earlier means it is still understood.

Stop expanding when you can explain where this change belongs, whom it affects, what must be protected, and how to verify it, with no important relationship affecting this step left unresolved. Before reading further back, ask yourself, “What decision will this help me make?” An interruption is not completion. When an outcome is unknown, verify actual external effects before repeating an action merely because its success was not recorded.

### Optional local navigation

When an automatic directory is wanted, use the standard-library [navigation script](../scripts/build_navigation.py). It reads the existing entry plus explicitly selected scopes, without Git, network requests, model calls, or source edits:

```text
python <skill>/scripts/build_navigation.py build --entry <project>/PROJECT-LEDGER.md --scope . --scope design --output <project>/navigation.json
python <skill>/scripts/build_navigation.py locate --index <project>/navigation.json --file design/current.md --heading "Current decision"
```

Each `--scope` is a directory's immediate Markdown files or one Markdown file, relative to the entry's parent (absolute paths also work). Repeat it for existing material directories; no separate file list is needed. Hidden/linked paths and the two output files are excluded; `--exclude` optionally omits a path. Links are listed, not followed. Entry-linked files and additionally discovered files are distinguished without declaring either current or accepted.

One extraction produces JSON and sibling Markdown: file fingerprints, heading hierarchy and line ranges, links, and document-opening/ancestor introduction locations. The opening is candidate context, not a proven global constraint; it follows the initial descending title chain through its first body. Heading titles link to absolute source paths and line numbers in Codex. Outputs are disposable; unchanged builds do not rewrite them. `locate` rereads only the selected source, reports whole-file changes and current positions, and never guesses a moved file or duplicate title. Repeat `--heading` from ancestor to child to disambiguate. A changed file's unique title match is a current locator, not proof of the old section's identity or meaning. Use the returned context and relevant source qualifications before relying on it; rebuild saved links after source positions change.

With a unique heading match, `links` contains only that section (including descendants) and the returned opening/context ranges; without a heading it remains file-wide.

Build again when discovery of new files/chapters is needed; locating an old hit does not check that coverage. Read/discovery failures, missing targets and ambiguity return a nonzero exit code; a partial build still lists failures. Common ATX/Setext headings and ordinary Markdown links are supported, not full CommonMark/HTML semantics. Use source search for unsupported syntax or other context dependencies. Frozen sources stay untouched; the tool neither summarizes content nor determines status, authorization or evidence applicability. Script regression: `python <skill>/scripts/test_build_navigation.py`.

## 9. Multiple roles and concurrent updates

Choose who writes a record based on its contents and keep the project’s existing filename. Share a record when different contributors own separate items and can tell when their own entries need to change. For example, if a task list contains pending items owned by several people, each person updates their own item. When one person makes and maintains all the judgments in a document, that person is its sole writer. The file needs no editing boundaries or owner labels, however many people read it.

When several people know about a change, identify who is responsible for confirming the particular statement. The person who verified the outcome records it, the person responsible for the next assignment updates it, and the person who performed the review records the verdict. Maintain each shared fact in its owning section.

In a shared document, divide editing areas by subject or section. Each owner maintains the results and checkpoint for their area. On the first edit to each area, put its current maintainer’s name and session ID once on the line below that area’s heading. The area extends to the next heading at the same or a higher level. Replace the owner label on succession. Remove obsolete sections while preserving valid facts and necessary original evidence. Edit only the sections your project authorizes you to maintain.
When editing a text passage in a ledger with one or several writers, start from the latest text at the target location and change only the part that needs updating. First ask, “Besides the text, which screenshots, attachments, or original evidence does this passage reference? After replacing it, can those materials still be found and understood correctly?” Insert and check the replacement wording at the original location before removing the superseded wording. Never overwrite the whole file or overwrite an entire paragraph with a rewrite.
Preserve the evidence for unresolved disagreements.

## 10. Updating includes deletion

Delete incorrect plan text, expired conditions, superseded arrangements, duplicate explanations, and useless process detail. If an important mistaken judgment is worth revisiting, retain only the brief causal explanation described in section 5. Otherwise delete it; moving clutter into an archive preserves the burden. A summary at the top does not excuse an accumulating body.

Retain explanations of current implementation responsibilities, dependencies, and connections, along with valid constraints, unresolved risks, unknown external effects, and necessary evidence that cannot be reconstructed. When closing a task, look at the entry you are updating and ask yourself, “What would the next person do if they followed this statement? Is that still the right thing to do today? If the statement is out of date, remove it from here. To keep it, what specific task needs it now?” Length and reading frequency do not determine what to keep. Stop once the update lets someone continue and locate the key issue.
