# Solution Patterns

Ways to fix, redesign, or rethink a struggling AI task. Use in Step 4. Always confirm current best practice through search; tools and techniques here change quickly, so treat these as patterns to look up, not as final recommendations.

## Contents

1. The central question: who should do this step?
2. Patterns that work (quick to deep)
3. Creative reframes
4. When to change the goal or not use AI
5. Cost and speed thinking (without math)
6. How to present options

## 1. The central question: who should do this step?

For every step in the user's task, pick the best "worker":

| Worker | Best at | Cost and speed |
|---|---|---|
| **The AI** | Understanding messy language, judging, summarizing, translating between formats, handling exceptions, explaining | Slowest and most expensive per step; can vary |
| **Ordinary software** (scripts, spreadsheets, databases, formulas, regex, existing apps) | Exact counting, math, sorting, filtering, repeating the same thing thousands of times, matching rules, formatting | Nearly instant and nearly free; same result every time |
| **A specialized tool or service** (OCR, PDF parser, search engine, solver, API) | One narrow job done very well | Usually cheap and fast |
| **A person** | Final approval, taste, accountability, rare edge cases | Slow, but best for high-stakes decisions |

A struggling agent is often one where the AI has been given every step, including ones that belong to software. Moving those steps over often makes the whole thing faster, cheaper, and more reliable at once.

Reminder to the user (in plain terms): the AI doesn't have to *do* the work to be useful. It can *arrange* the work: write the script, set up the spreadsheet, choose which tool to call, interpret the result.

## 2. Patterns that work (quick to deep)

### Quick wins (minutes to an hour)

1. **Give exact jobs to a calculator or code tool.** For counting, totals, dates, sorting, deduping, comparisons. The AI calls the tool and reports the answer, instead of working it out in its head.
2. **Shrink what the AI reads.** Extract the text from the PDF first. Filter the spreadsheet to relevant rows. Search the document for the relevant section instead of pasting all of it. Less clutter means lower cost and better focus.
3. **Cut unnecessary steps and tools.** Remove tools the task doesn't need. Make tools return short results. Ask whether each step earns its keep.
4. **Add a stop rule.** Maximum number of steps, a budget, or a clear "done" definition, so the agent can't wander or loop indefinitely.
5. **Fix the answer format.** Ask for a fixed structure (a table, labeled fields) so results are consistent and easy to check.
6. **Clarify the instructions.** One clear goal, a few prioritized rules, one or two examples of good output. Remove contradictions.
7. **Start fresh at natural breakpoints.** New session per phase or per batch instead of one endless conversation.

### Proper redesigns (a day or more)

8. **Make it a pipeline with AI at the judgment points.** Fixed, ordinary steps do the plumbing (fetch, parse, loop, save, compare). The AI is called only where understanding is needed (classify, extract meaning, write). Many AI labs recommend fixed workflows over free-roaming agents whenever the steps are predictable; look for current guidance.
9. **Process in batches, save progress.** Handle items in small groups; write results to a file as you go; resume from where it stopped. This turns "one giant fragile run" into many small reliable ones.
10. **Verify with something independent.** Run the code and check it passes. Recompute totals with software. Compare to the source document. Check formats by program. Sample a few results for a person to review. Remember: asking the AI to "double-check" isn't independent.
11. **Right-size the model.** Cheaper, faster models for easy steps (classifying, reformatting); stronger ones for hard steps. Use "thinking" modes only where the step truly needs deep reasoning, since they cost more time and tokens.
12. **Use caching and batch options.** Many providers discount repeated text (caching) and offer cheaper bulk processing for jobs that aren't urgent. Check current provider documentation.
13. **Use specialized tools for known problems.** Document parsing/OCR for scans, solvers for scheduling, search for up-to-date facts, database queries for big data.
14. **Split work across fresh helpers.** Hand a self-contained subtask to a separate agent with its own clean desk, and take back only a short summary. Caveat: this can raise total cost; it helps focus and context, not always the bill.
15. **Build a small test set.** Collect 10 to 20 examples with known right answers. Run changes against them before scaling. It is the cheapest way to know whether a fix helped.
16. **Keep a person in the loop at the right moments.** Approval before irreversible actions; review of a random sample; exceptions flagged to a human.

### Retrieval and memory patterns

17. **Look things up instead of loading everything.** Search over documents (often called RAG, "retrieval") so the AI sees only the relevant pieces.
18. **Keep notes outside the conversation.** A progress file or short summary the agent can reread, instead of carrying the entire history.
19. **Trim old tool output.** Clear stale results from the conversation once used (some tools do this automatically; check current docs).

## 3. Creative reframes

Offer one or two of these when they fit. They often yield the biggest improvements.

- **"AI writes the program once; the program runs a thousand times."** Instead of the AI handling each of 2,000 items, have it write (and you test) a small script. Cost and variability drop sharply. The AI returns only for the leftover cases the script can't handle.
- **"AI as translator, not calculator."** Let the AI turn messy human input into a clean, structured form, then hand off to software that does the exact work (a solver, a formula, a database).
- **"Two-pass funnel."** A cheap, fast filter removes the obvious yeses and noes; the expensive AI looks only at the uncertain middle.
- **"Sample, learn, generalize."** Have the AI study a handful of examples to write rules or a template, then apply the rules by software.
- **"Check by a different route."** Verify with an independent method (reverse calculation, cross-reference, known totals) instead of asking the AI to look again.
- **"Use the structure that already exists."** Many websites have APIs; many PDFs contain real text; many spreadsheets already have formulas. A direct route often beats having the AI look at screens and pictures.
- **"Change what the AI sees."** A clean, well-organized input (tidy text, labeled fields) often matters more than a cleverer prompt.
- **"Make the problem smaller."** Break one giant request into independent mini-requests that can't contaminate each other.
- **"Let it say 'I don't know'."** Give it an explicit "not found / needs review" outcome so uncertainty gets flagged rather than invented around.
- **"Automate 90%, hand off 10%."** Many processes become worthwhile when the AI handles the routine cases and flags the rest for a person.

## 4. When to change the goal or not use AI

Be honest when it applies:

- The task needs **exact, guaranteed-correct** results at scale (legal totals, medical dosing, financial reporting) with no practical way to verify. AI should assist and a person or deterministic system should decide.
- The task is **fully mechanical** (the same rule applied to structured data). A script or spreadsheet is simpler, faster, cheaper, and more reliable. Using AI there is like hiring an expert to photocopy.
- The task is a **very large puzzle** where the best solution matters. Use a solver; let the AI only front-end it.
- The **cost of mistakes is high** and the **ability to detect mistakes is low**. Redesign so mistakes are detectable, or keep a person in charge.
- The **required quality is higher than current tools reach** for the specific material (for example, extremely degraded scans). Say so and describe what would have to improve.

Saying "AI isn't the right main tool here, but it can still help with X" is a useful finding, not a letdown.

## 5. Cost and speed thinking (without math)

Explain with images, not formulas:

- **Every step re-reads the whole conversation.** Long runs get costlier with each step, like a meeting where each new speaker first recaps everything said so far.
- **Pictures cost more than text.** Screens and scans are expensive to read compared with plain text.
- **Thinking costs.** Reasoning modes produce lots of hidden "working out" text, and you pay for it in time and usage.
- **Repeating beats re-deciding.** Doing something identical many times is the job of software; paying AI to re-decide each time is expensive.
- **Smaller desk, clearer head.** Giving less, better-chosen material usually improves cost and quality together.

When estimating improvement, give honest direction and rough scale ("this should cut usage substantially"), and recommend they measure before and after with their own task. Don't promise precise savings.

## 6. How to present options

- Offer **two to four** options, not ten. Rank by how much improvement each gives relative to effort.
- For each: what to change, what they'd gain, what it costs or risks, and who can do it (can they do it themselves, or do they need a developer?).
- Mark one as your **recommended next step**, and give a simple way to test it cheaply before committing.
- When a fix involves tools or code, keep the explanation conceptual unless the user clearly wants implementation details. Offer to go deeper on request.
- Say which parts are well-established practice and which are experimental or fast-moving.
