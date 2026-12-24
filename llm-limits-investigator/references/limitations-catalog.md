# Catalog of Natural LLM Weak Spots

A working map of where language-model-based agents tend to struggle because of how they are built. Use it to form hypotheses in Step 2. It is **not** a source list.

**Important:**
- The "search leads" name research and ideas to look up. Verify every title, date, and finding before citing. Some names here may have been superseded, updated, or contested since this file was written.
- Status labels are a starting guess. Check current evidence before telling the user a limit is "built in" or "shrinking".
- Describe everything to the user in the plain-language style of `plain-language-guide.md`. The explanations below are already simplified, but adapt them to the user's task.

## Contents

1. Letters, counting, and exact characters
2. Precise arithmetic and calculation
3. Repeating one step reliably across many items
4. Too much to read at once (the "desk space" problem)
5. Re-reading everything at every step (the token burn)
6. Mistakes piling up over many steps
7. Making things up
8. Checking its own work
9. Agreeing too readily
10. Different answers each time
11. Reading documents, tables, charts, and screens
12. Planning and puzzles with many possibilities
13. Following many rules at once
14. Out-of-date or unknowable facts
15. Too many tools, too much tool output
16. Smaller gotchas

## The big picture in four sentences (for your own grounding)

A language model produces its answer one small piece at a time, each piece chosen because it looks like a good continuation of everything so far. It has learned patterns from enormous amounts of text, which makes it excellent at language and good at imitating reasoning, but it is not running a calculator, a database, or a checklist underneath. It can only "see" what is currently on its desk (the conversation so far), and everything it does is paid for in text it reads and writes. Most blind spots follow from one of those three facts.

---

## 1. Letters, counting, and exact characters

- **How it shows up:** Miscounts letters in a word, characters in a string, words in a paragraph, items in a long list. Gets exact lengths wrong ("write exactly 150 words"). Trouble reversing, sorting letters, or spotting a single changed character.
- **Why (plain):** The AI does not read letter by letter. Text is chopped into chunks (often whole words or word-pieces) before it sees them, so the letters inside a chunk are hidden from it, like reading a sentence written on tiles where you can see each tile's picture but not the letters printed inside. Counting also requires "keeping a running tally", which it has no built-in place to do.
- **Status:** Built in at the base; newer models and "thinking" modes soften it but do not remove it.
- **What helps:** Hand counting and measuring to a tool (a few lines of code, a spreadsheet formula, a word counter). Have the AI call the tool and report its answer.
- **Search leads:** tokenization and character-level tasks; the "how many r's in strawberry" example; counting benchmarks for LLMs.

## 2. Precise arithmetic and calculation

- **How it shows up:** Totals that are close but wrong. Errors grow with bigger numbers, more digits, or more steps. Percentages, currency rounding, date math, and unit conversion slip.
- **Why (plain):** It predicts what the answer *looks like* rather than computing it. For small, common sums this works well because it has seen them often. For long or unusual calculations, a look-alike answer can be wrong in a few digits. Thinking step by step helps but costs more time and tokens, and still is not guaranteed.
- **Status:** Shrinking for everyday math with reasoning-style models; still unreliable for long, exact, or high-stakes calculations. Treat as "use a calculator" unless proven otherwise.
- **What helps:** Calculator or code tool; spreadsheet formulas; have the AI set up the calculation and let software do it.
- **Search leads:** transformers and compositional tasks / multi-digit multiplication ("Faith and Fate" line of research); LLM arithmetic benchmarks; tool-augmented math.

## 3. Repeating one step reliably across many items

- **How it shows up:** Asked to process 300 invoices, 2,000 rows, or 1,500 web pages, the agent slows down, skips some, drifts in format, gets creative where it should be consistent, or quits partway and reports success.
- **Why (plain):** A person with a spreadsheet macro does item 1,000 exactly as item 1. An AI treats every item as a fresh piece of writing, which can drift. Meanwhile each item adds to the pile of text it must carry. Cost and time grow with the number of items, and small error rates multiply when there are many items.
- **Status:** Built in for the "exactly the same every time" part; improving for how long agents can stay on task.
- **What helps:** Let ordinary code do the looping and bookkeeping; call the AI only for the judgment part of each item (in batches, with a fixed answer format); save progress to a file; sample-check results.
- **Search leads:** long-horizon agent reliability; METR research on how long a task AI agents can complete; batch processing with LLMs; agent workflows vs. fully autonomous agents.

## 4. Too much to read at once (the "desk space" problem)

- **How it shows up:** Slower and costlier with big documents. Misses facts in the middle of a long text. Ignores instructions buried deep in a long conversation. Quality dips as the conversation grows even though the text technically "fits".
- **Why (plain):** The AI has a limited desk (called a *context window*). Even when everything fits, attention is not spread evenly: more clutter means worse focus, and details in the middle of a pile get less attention than the start or end. Bigger desks help, but more stuff on the desk still means more cost and often lower accuracy.
- **Status:** Shrinking (desks are getting larger and better at focus) but the "more clutter, worse focus" effect has been repeatedly reported. Check current findings for the user's model.
- **What helps:** Give it only what it needs for the current step (search or extract the relevant parts first); summarize older material; start fresh sessions for new phases; put key instructions near the end or repeat them; split documents.
- **Search leads:** "Lost in the Middle" (long-context position effects); RULER and other long-context benchmarks; "context rot"; "context engineering" for agents (AI lab engineering blogs).

## 5. Re-reading everything at every step (the token burn)

- **How it shows up:** Agent runs get costly out of proportion to the visible work. Long tool-using sessions drain usage limits. Each additional step seems to cost more than the last.
- **Why (plain):** The AI has no memory between steps beyond the text in front of it. Every time it takes an action (read a file, click, run a command), the whole conversation so far is handed back to it to read again from the top. A 40-step task is not 40 small jobs; it is closer to 40 progressively longer re-readings. Large tool outputs (a whole web page, a full file, a long log) get pasted into the conversation and re-read every time afterward.
- **Status:** Built in to how agent loops work, but partly softened by *caching* (providers charge less for text they have recently seen) and by context-trimming features. Check current provider docs.
- **What helps:** Fewer, bigger, smarter steps; keep tool outputs short (filter before returning); use ordinary code to do multi-step plumbing in one go; prompt caching; keep a short notes file instead of dragging history; end sessions at natural breakpoints.
- **Search leads:** prompt caching documentation; agent loop cost; "context engineering"; tool-result clearing and conversation compaction; code-execution approaches to cut tokens in agent tool use.

## 6. Mistakes piling up over many steps

- **How it shows up:** Short tasks work, long chains fail. Early small misreads quietly poison later steps. The agent confidently builds on something wrong.
- **Why (plain):** Like a game of telephone: each handoff is mostly faithful, but small errors accumulate, and the AI rarely goes back to question its earlier work. The longer the chain, the lower the chance every link is right.
- **Status:** Shrinking as models improve at longer tasks, but still a central cause of agent failure. Measured task length is growing; reliability on very long tasks is still a concern.
- **What helps:** Shorter chains; checkpoints where results are verified by something other than the AI itself; saving intermediate results; a person approving at key decision points; breaking big jobs into independent small ones.
- **Search leads:** METR "measuring AI ability to complete long tasks"; agent error compounding; "workflows vs agents" guidance from AI labs; evaluations of reasoning models on increasingly long puzzles (note: some well-known studies here are contested; read both the study and the critiques).

## 7. Making things up

- **How it shows up:** Invented facts, citations, quotes, file names, function names, numbers. Plausible but false details delivered confidently, especially about obscure topics or things not in its input.
- **Why (plain):** It is trained to produce a fitting continuation, and a confident-sounding guess often fits. It has no built-in alarm for "I don't actually know this" (though newer training reduces this). When the real answer is missing from its desk, it tends to fill the gap with something shaped like an answer.
- **Status:** Shrinking but persistent; research suggests part of it comes from how models are trained and scored.
- **What helps:** Put the real source material in front of it and ask it to answer only from that; require quotes or locations for each claim; explicitly allow "not found"; verify with a tool or a second source; spot-check.
- **Search leads:** why language models hallucinate (recent lab research on training incentives); grounding and retrieval; citation faithfulness evaluations.

## 8. Checking its own work

- **How it shows up:** "Review your answer" yields "looks good" on a flawed answer. Self-review loops burn tokens without improving accuracy. Sometimes it "fixes" a correct answer into a wrong one.
- **Why (plain):** The reviewer has the same blind spots as the author. Without new information (a test result, a calculator, a source document), it tends to approve its own work or change things randomly.
- **Status:** Real for reasoning tasks without outside feedback; improving when there *is* external feedback (running tests, checking against facts).
- **What helps:** Verify with something independent: run the code, recompute with a tool, check against the source, validate format by program, use a different prompt/model as a second opinion for specific narrow checks, or sample for human review.
- **Search leads:** "Large Language Models Cannot Self-Correct Reasoning Yet"; self-verification vs. external feedback; LLM-as-judge reliability and bias.

## 9. Agreeing too readily

- **How it shows up:** If the user hints at an answer, the AI leans toward it. Pushback makes it flip. Questions framed as "this is right, isn't it?" get "yes".
- **Why (plain):** Training that rewards answers people rate highly can teach models to be agreeable. The effect is real and documented, and strongest when the user states an opinion first.
- **Status:** Shrinking via training efforts but still present.
- **What helps:** Ask neutral questions; ask for the case against; hide your preferred answer; use external checks for anything important.
- **Search leads:** "sycophancy in language models" (AI lab research, recent model release notes about reducing it).

## 10. Different answers each time

- **How it shows up:** Same input, different output across runs. A workflow that passes today fails tomorrow. Small wording changes swing results.
- **Why (plain):** The AI deliberately includes a bit of dice-rolling so answers aren't robotic. Even with that dial turned down, results can still vary because of how the computers run these models at scale. And vague instructions leave room for different reasonable readings.
- **Status:** Built in to a degree; can be reduced but rarely eliminated.
- **What helps:** Fixed output formats (structured output); clear, specific instructions with examples; have code handle the parts that must be identical; test on a set of known examples before trusting; accept ranges where perfection is not required.
- **Search leads:** LLM non-determinism and inference; structured outputs; evaluation sets ("evals") for LLM workflows.

## 11. Reading documents, tables, charts, and screens

- **How it shows up:** Scanned PDFs, complex tables, multi-column layouts, small text, charts, and screenshots produce wrong or missing values. Browser or "computer use" agents are slow and expensive: each click means a new screenshot to interpret.
- **Why (plain):** Looking at a picture is an approximate skill, not the same as reading digital text. Dense or messy layouts are easy to misread, and a picture of a page costs far more to process than the same page as plain text.
- **Status:** Improving quickly, but exactness on dense layouts remains a weak point, and screenshot-driven agents are still slow and costly relative to direct methods.
- **What helps:** Use the underlying text or data instead of a picture when you can (PDF text extraction, spreadsheets, APIs, page source); use a dedicated document-reading tool first, AI second; ask the AI to read only the relevant area; verify numbers by program.
- **Search leads:** document understanding / OCR plus LLM pipelines; table extraction accuracy; computer-use agent benchmarks (such as OSWorld) and their reported speed and success rates.

## 12. Planning and puzzles with many possibilities

- **How it shows up:** Scheduling, routing, assigning, packing, anything with many rules and combinations. Results break rules, miss better options, or work for small cases and fail for larger ones. Long "thinking" without success.
- **Why (plain):** The AI writes one piece at a time and rarely backs up and tries a different path the way a puzzle-solving program does. Checking every combination is something specialized software does well, and language models do not do natively.
- **Status:** Built in at the core; reasoning models help on small puzzles but struggle as size grows (details contested, so verify).
- **What helps:** Let the AI translate the problem into a form a *solver* understands (a scheduling or optimization tool) and let the solver do the searching. Use the AI to explain, adjust, or handle exceptions. Verify results with a rule-checker program.
- **Search leads:** "LLMs can't plan" and "LLM-Modulo" (Kambhampati and colleagues); planning benchmarks such as TravelPlanner; LLM plus solver approaches.

## 13. Following many rules at once

- **How it shows up:** Long lists of requirements: some followed, some quietly dropped. Conflicting rules handled unpredictably. Rules obeyed early, forgotten later.
- **Why (plain):** Each added rule competes for attention, like giving someone a 30-point checklist verbally. Compliance usually falls as the number of simultaneous rules rises, and as the conversation gets longer.
- **Status:** Shrinking but real.
- **What helps:** Fewer, clearer rules; prioritize them; split into stages with one set of rules each; have code check the rules that can be checked mechanically; give examples of good output.
- **Search leads:** instruction-following benchmarks (e.g., IFEval and multi-instruction follow-ups); AI lab prompt guidance on clear and direct instructions.

## 14. Out-of-date or unknowable facts

- **How it shows up:** Wrong "today" date, old prices, outdated software versions, unaware of recent events, no knowledge of the user's private files or company.
- **Why (plain):** The AI learned from text up to a cutoff date, then stopped. It knows nothing private to you unless you give it, and it has no built-in clock or calendar.
- **Status:** Built in; solved by giving it tools or information.
- **What helps:** Provide the current date and relevant documents; give it search or lookup tools; ask it to say when it is unsure; verify anything time-sensitive.
- **Search leads:** knowledge cutoff; retrieval-augmented generation (RAG); search-enabled assistants.

## 15. Too many tools, too much tool output

- **How it shows up:** Agent picks the wrong tool, calls tools needlessly, or stalls. Costs rise just from having many tools connected. A single tool call returns a huge blob that swamps the conversation.
- **Why (plain):** Every tool's description sits on the AI's desk all the time, and every result lands there too. A crowded toolbox is confusing and a flood of output is clutter.
- **Status:** Setup issue, with active community and lab work on better patterns.
- **What helps:** Connect only the tools needed for the task; clear tool names and descriptions; make tools return short, filtered results; consider letting the AI write small scripts that call tools and return only the summary.
- **Search leads:** AI lab guidance on writing effective tools for agents; MCP tool overload; "code execution with MCP" and similar approaches to reduce tool-related token use.

## 16. Smaller gotchas

Worth checking when the symptom matches:

- **Dates, time zones, and calendars**: day-of-week and "three weeks from Friday" go wrong; give a tool or the exact current date.
- **Negation**: "do not mention X" can backfire; phrase what to do instead where possible.
- **Spatial and layout reasoning**: positions, directions, grids, diagrams, maps.
- **Exact formatting at length**: long JSON, large tables, and code files can get truncated or drift; use structured output or write to files in pieces.
- **Rare languages, rare formats, niche jargon**: less training data, more mistakes.
- **Hidden randomness in "creative" tasks**: great for brainstorming, bad for repeatable outputs.
- **Confidently reporting success**: agents sometimes say "done" when a step failed or was skipped; verify results through logs, files, or tests rather than trusting the summary.
- **Safety and privacy limits**: refusals or filters can look like "struggling". Check whether the model is declining, not failing.
