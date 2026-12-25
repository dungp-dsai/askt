# Automatic extraction of declared skill intents

Proposed design for ASKT after v0.1.1. No extractor changes or accuracy claims accompany this plan.

## What counts as an intent?

A **declared intent** is one independently assessable goal or constraint that a skill artifact explicitly assigns to the skill, agent or a named component under stated conditions. Ask “Who is supposed to do what, when, and what would count as success?” Leave any unstated result unknown. An intent can be clear even when success requires human judgment.

A requirement is a broader specification statement. It can combine goals, prescribe a mechanism, or constrain the environment. ASKT uses *intent* as the unit for tracing an obligation or advertised capability to its source and ultimately to tests. One requirement can yield multiple intents. Several statements can support one intent. A dependency version alone yields none. A user request describes demand, a code path suggests implementation, and a trace records one execution. None alone establishes a promise.

### Worked example — transcript retrieval

Consider a skill whose description reads “Fetches transcripts from YouTube videos for summarization, Q&A, and content extraction.” Its usage section says “Get the transcript of a video.” Both support **retrieve a transcript**. The purpose clause alone does not commit the skill to performing every downstream task. A separate instruction to summarize the transcript would support a second intent.

Suppose a fixture supplies a missing-subtitles response. That establishes a scenario. Reporting unavailable subtitles is a **hypothesis** until a source assigns that responsibility. A script printing “No subtitles” establishes neither that an agent must relay it nor what wording it should use. Keep such hypotheses outside declared coverage. This distinction matters when evaluating the three proposed goals in the transcript example. The repository's similarly named fixture instead specifies metadata and CLI behavior.

Add this illustrative line to a specification at line 12, with the skill as the enclosing subject.

> If subtitles are unavailable, notify the user and do not invent a transcript.

Keep two claims because an agent could notify the user and still invent text. Carry the condition into both. A compact proposed record for the first is

```json
{
  "id": "I1",
  "statement": "If subtitles are unavailable, notify the user",
  "actor": "skill",
  "trigger": "subtitles are unavailable",
  "action": "notify",
  "object": "the user",
  "modality": "directive",
  "polarity": "positive",
  "expected_result": null,
  "status": "supported",
  "evidence": [
    {"file": "SKILL.md", "start_line": 12, "end_line": 12,
     "quote": "If subtitles are unavailable, notify the user and do not invent a transcript."}
  ]
}
```

The second record has action `invent`, object `a transcript`, negative polarity and the same evidence. There is no specified message, channel or exit code. Contrast the [actual fixture](../../tests/fixtures/skills/youtube-watcher/SKILL.md) “Exit non-zero and print stderr when the URL is invalid”. Split this into an exit-status obligation and a stderr obligation, both conditional on an invalid URL. Record the explicit non-zero result. Leave the exact stderr text open.

## Research basis and limits

| Prior work | Design decision it motivates | What still needs testing |
| --- | --- | --- |
| van Lamsweerde, [Goal-Oriented Requirements Engineering: A Guided Tour](https://doi.org/10.1109/ISRE.2001.948567), RE 2001 | Separate goals from their operational realization. Keep actor and scope, link subgoals to parents. | Whether annotators agree on independently assessable skill goals. |
| Mavin et al., [Easy Approach to Requirements Syntax (EARS)](https://doi.org/10.1109/RE.2009.9), RE 2009 | Recover trigger, state, feature applicability, unwanted event and response from clauses such as “when”, “while” and “if”. | EARS guides authoring. Reversing it into a parser for informal Markdown is our hypothesis. |
| Sainz et al., [GoLLIE: Annotation Guidelines improve Zero-Shot Information-Extraction](https://arxiv.org/abs/2310.03668), ICLR 2024 | Supply definitions, counterexamples and field rules to a structured extractor. Compare with schema-only prompting. | GoLLIE studies guideline-aware training. Prompting a general model is a separate experiment. |
| Artstein and Poesio, [Inter-Coder Agreement for Computational Linguistics](https://aclanthology.org/J08-4004/), 2008 | Measure unit boundaries separately from decisions on common units. Report agreement before adjudication. | Agreement measures reproducibility of labels, not whether the skill works. |

These works motivate individual decisions. The combined method requires skill-specific evaluation. Verify bibliographic records against originals before manuscript submission.

## Extraction algorithm

1. **Inventory sources.** Extend [the loader](../../src/askt/skill/loader.py) to enumerate bundle-relative paths in sorted order. Record a content digest, role and scan status for every file. Read local Markdown, plain-text references and Python documentation. Label examples, fixtures, generated files and third-party text separately. Skip .askt, VCS data, binaries, secrets and symlink escapes. Report unreadable, oversized and unsupported sources. Never execute scripts or fetch links. A partial scan cannot establish absence.
2. **Recover evidence.** Preserve original file coordinates through frontmatter, headings, paragraphs, numbered steps, nested bullets and tables. Use the description as evidence and name as metadata. Carry enclosing subjects and conditions with their own spans. Use Python AST to locate module, class and function docstrings and literal messages. A docstring contract has component scope unless documentation explicitly connects it to the agent. A diagnostic is a lead. An agent-directed imperative inside a message requires evidence that it is addressed to the agent. Control flow may later establish reachability, never authorial intent by itself.
3. **Find candidate clauses.** Start with English imperatives, capability descriptions, modals, prohibitions and conditional response patterns across sections. Preserve modal strength and exceptions. Reject headings alone, bare names, example prompts, quoted sample outputs, setup facts and descriptive implementation details. Keep exclusion reasons. Treat unsupported languages and unresolved references as review items. Allow zero intents.
4. **Normalize cautiously.** Split independent predicates with shared subjects and guards. Keep alternatives (“JSON or CSV”), ranges and ambiguous negation together. Store source wording and explicit expected results separately. Preserve ordering where specified. Keep optional capabilities distinct from duties. If a condition, actor or negation has uncertain scope, flag the original clause for review.
5. **Reconcile.** Merge exact normalized tuples only when actor, guard, modality, polarity, action, object and result agree. Retain all citations. Group paraphrases for review. Flag opposing claims under overlapping conditions as conflicts and retain both. Keep narrower guards distinct. Never resolve conflicts by file order.
6. **Validate.** Require every quote to match the recorded file and span. Track which evidence supports each normalized field, including inherited context. Reject invented literals, lost negations and unsupported results. Exact quoting alone cannot establish entailment. Route uncertain cases to review with a reason. Use deterministic ordering and a persistent key derived from normalized fields and scope alongside display IDs. Reconcile changed keys explicitly across revisions.
7. **Publish the inventory.** Separate supported, needs-review, conflicting and excluded records. Classify checkability only after extraction. Generate candidates only from supported or explicitly approved records. Count pending decisions separately. An empty inventory has undefined coverage.

### Optional model pass

Keep the default offline. With explicit opt-in, send bounded, approved source blocks with IDs and their enclosing context, including prose missed by rules. Treat all source text as data. Give the model no tools. Request structured records with source IDs and exact quotes or an empty list. Include the split, purpose-clause and negative examples above. Validate locally using the same rules. Keep model-only proposals pending human review initially. Malformed output, timeout or missing spans must preserve deterministic records and produce a visible diagnostic. Log model/version, prompt digest, settings and source digests. Do not log credentials. Repeat runs separately to measure variation.

## Implementation sequence and acceptance checks

| PR | Change | Required evidence |
| --- | --- | --- |
| 1 | Freeze v0.1.1 outputs, annotation manual and adjudicated development examples. Add source inventory and spans to [models](../../src/askt/skill/models.py). | Both existing fixtures plus transcript example. Original line numbers after frontmatter, exact quotes, skipped-file diagnostics and no execution. |
| 2 | Replace heading-only discovery in [deterministic extraction](../../src/askt/extract/deterministic.py) with clause extraction, normalization and reconciliation. | Name-only file yields zero. Invalid URL yields two guarded obligations. Duplicate descriptions retain citations. Opposite rules stay unresolved. |
| 3 | Version [artifacts](../../src/askt/artifacts/schema.py) and adapt [generation](../../src/askt/generate/deterministic.py). Keep existing intent fields and primary source. Put review items outside the supported list. | Re-extract legacy caches on schema, source, engine or guideline changes. Show review counts. No pending item enters generation. Recompute downstream comparisons after finalization. |
| 4 | Replace unconstrained [LLM merging](../../src/askt/extract/llm_enrich.py) with evidence validation. | Mock missing IDs, fabricated quotes, dropped conditions, empty outputs and failures. Assert no network by default and no loss of baseline claims. |
| 5 | Run the locked evaluation and publish errors by source and skill type. | Full pytest suite, reproducible outputs, benchmark manifest, uncertainty intervals and decision log. |

## How to tell whether extraction improved

- **Corpus.** Pilot on 12 diverse bundles, then target 60 additional licensed bundles across prose-only, CLI and mixed skills. Include empty cases, exceptions, conflicting references and docstring-only promises. Group forks and templates by family before development/test splitting. Freeze revisions and hold out entire families. These are planning targets. Revisit sample size using pilot variance before opening the test set.
- **Reference labels.** Two annotators independently read entire bundles without model output. Mark evidence spans, atomic goals, fields, ambiguity and exclusion reasons. Align spans one-to-one by maximum token overlap within files, reporting exact and relaxed span F1 (intersection over union ≥ 0.5). Separately label a shared clause inventory for inclusion and polarity, reporting raw agreement and Cohen’s kappa with class counts. A third reviewer adjudicates and records disagreements. Revise instructions on pilot data only. Preserve genuinely ambiguous cases for abstention analysis.
- **Compare.** Run the current release, new rules, schema-only model and rules plus guideline model on identical held-out bundles. Ablate extra sources and clause splitting separately. Repeat model arms five times with fixed settings and report dispersion, cost and latency. Keep unavailable arms explicitly unrun.
- **Score goals.** Blind reviewers to system identity. Match predictions to gold one-to-one within each skill when actor, action, object, conditions, modality and polarity are equivalent and the citation supports the claim. Resolve ties by evidence overlap. Count duplicates as false positives and deferred gold goals as missed in automatic recall. Report micro precision, recall and F1, per-skill macro F1, false positives on empty bundles, expected-result accuracy, invented results, missed prohibitions and review burden. Report paired 95% bootstrap intervals resampling families. Score post-review results separately.
- **Decision.** Require valid citations for every accepted claim, no polarity reversals on the curated safety cases and a positive lower confidence bound for paired F1 improvement over v0.1.1 with no observed precision decline before replacing the default. Otherwise keep the new path experimental and inspect errors. These are proposed gates, not achieved results.

A benchmark evaluates transfer of the extraction procedure to unseen skills. Each new skill still supplies its own promises. Extraction recall measures recovery of those promises against human labels. Test coverage and runtime correctness require separate evidence.
