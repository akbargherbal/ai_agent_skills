# Plain-Language Guide

Read this before drafting anything the user will see. The goal: a smart person with a college degree in an unrelated field can read it once and come away understanding what is going wrong, why, and what to do. They should never feel talked down to, and never feel lost.

## Contents

1. Writing rules
2. Jargon translations
3. Analogies that work
4. Explaining research findings
5. Before and after examples
6. Final checklist

## 1. Writing rules

- **Write for a smart friend from another field.** Respect their intelligence; don't assume their vocabulary.
- **Short sentences, everyday words.** One idea per sentence. Prefer "use" over "utilize", "limit" over "constraint", "step" over "iteration".
- **No math.** No equations, formulas, probabilities, or statistical terms. If a number really helps, use a plain one ("about half", "most of the time") and say where it comes from.
- **Jargon is allowed only when it earns its place.** If a technical term will help them search or talk to others (for example, "context window"), introduce it *after* the plain explanation: "the AI's desk space (the technical term is *context window*)". Use it a few times at most, then keep going consistently with one term.
- **Never use unexplained abbreviations.** Spell out or avoid: RAG, MCP, LLM, API, JSON, OCR, token. If you need one, explain it in a short clause the first time.
- **Lead with meaning.** State the point, then the explanation. "Your agent is slow because it re-reads the whole conversation at every step. Here's what that means."
- **Make it concrete.** Tie each explanation to the user's own task: their files, their numbers, their steps.
- **One analogy per idea, used well.** Pick the analogy that fits and stay with it. Do not stack several metaphors in one paragraph.
- **Be honest about uncertainty in plain words.** "Researchers mostly agree...", "Early evidence suggests...", "I couldn't find solid evidence on this."
- **Warm, not chirpy.** Calm, encouraging, practical. No hype, no doom, no jokes at the user's expense.
- **Acknowledge what works.** Many agents get 80% right. Say so.
- **Avoid blame.** "Most people run into this" rather than "you should have".

## 2. Jargon translations

| Technical term | Say instead (and optionally name the term once) |
|---|---|
| LLM / large language model | The AI model; the "brain" behind the chatbot or agent |
| Agent | An AI that can take actions in a loop: look, decide, use a tool, look again |
| Token | A small chunk of text the AI reads and writes (roughly part of a word). You pay and wait by the chunk |
| Context window | The AI's desk space: how much it can have in front of it at once |
| Prompt | The instructions you give it |
| System prompt / skill | The standing instructions or playbook the AI follows |
| Tool use / function calling | The AI asking another program to do something (calculate, search, open a file) |
| Hallucination | Making things up that sound right |
| Inference | The AI producing an answer |
| Autoregressive / next-token prediction | It writes one piece at a time, each piece chosen to fit what came before |
| Temperature | A "dice-roll" setting: how adventurous or predictable its choices are |
| Non-deterministic | Doesn't give exactly the same answer every time |
| RAG (retrieval-augmented generation) | Looking up the relevant pages first, then answering from them |
| Embeddings / vector search | Search that matches by meaning rather than exact words |
| Fine-tuning | Extra training to specialize the AI |
| Reasoning model / "thinking" mode | A setting where the AI writes out its working before answering: often better on hard problems, slower and costlier |
| Chain of thought | Showing its working step by step |
| Benchmark | A standard test used to compare AI models |
| Eval | A test set you build for your own task to see if changes help |
| Multimodal / vision | Able to look at images as well as text |
| OCR | Turning a picture of text into real text |
| MCP | A standard way to plug tools and data into an AI |
| Subagent | A helper AI given a small separate job |
| Prompt caching | A discount for text the AI recently saw, like not re-explaining the background to someone who just heard it |
| Context rot / degradation | The AI's focus getting worse as its desk gets more cluttered |
| Latency | How long you wait |
| Parameters / weights | Skip; the user rarely needs these |
| Transformer / attention | Mention only if essential: "the design that lets the AI weigh which parts of the text matter for each word" |
| Sycophancy | Telling you what you seem to want to hear |
| Deterministic | Does the same thing every single time, like a calculator |
| Orchestration | The plan that decides which step happens when |

## 3. Analogies that work

Use these as raw material; adapt them to the user's case.

- **Desk space** (context window): "Imagine your AI works at a desk. Everything it's thinking about has to be spread out on the desk. A bigger desk helps, but a cluttered desk still means worse focus."
- **Re-reading from the top** (agent cost): "Every time the AI takes a step, it's like someone who has to re-read the entire meeting notes from page one before saying their next sentence."
- **Telephone game** (compounding mistakes): "Each step is mostly faithful, but small mistakes pile up as the message passes along."
- **Brilliant intern vs. macro** (bulk repetition): "A smart intern can do each item well, but gets tired, creative, or sloppy by item 400. A spreadsheet macro does item 400 exactly like item 1."
- **Tiles with hidden letters** (counting letters): "The AI reads in chunks, like word tiles. It can see the tile but not easily the letters printed inside."
- **Plausible-sounding autopilot** (making things up): "It's brilliant at writing what *sounds* right. When it doesn't know, 'sounds right' and 'is right' can come apart."
- **Marking your own homework** (self-checking): "The same mind that made the mistake is checking for it, so it tends to agree with itself."
- **Photograph vs. the actual document** (visuals): "Reading a photo of a spreadsheet is harder, slower, and less exact than reading the spreadsheet."
- **Photocopying with an expert** (using AI for mechanical work): "Using AI for purely mechanical steps is like hiring an architect to photocopy."
- **Translator, not calculator**: "Its strength is understanding what you mean and turning it into something else. Let a calculator do the calculating."
- **Dice-rolling** (inconsistency): "It deliberately mixes in a bit of chance so it doesn't sound robotic. Great for brainstorming, awkward for repeatable work."
- **Yes-person** (agreeing too readily): "It's trained to be helpful and agreeable, which can drift into telling you what you seem to want."
- **Toolbox clutter** (too many tools): "Handing someone 80 tools and asking for a quick repair slows them down."
- **Puzzle solver vs. storyteller** (planning): "It tells a story one word at a time. A puzzle solver tries and discards combinations. Different skills."

## 4. Explaining research findings

For each study or source you use:

1. **What they wanted to know** (one plain sentence).
2. **What they did**, in everyday terms ("they hid a fact at different positions in long documents and checked whether the AI found it").
3. **What they found**, without statistics ("it found facts near the start and end more reliably than ones in the middle").
4. **What it means for the user's task** (tie it back).
5. **Caveat** if there is one ("this was tested on older models; newer ones may do better, but the pattern has shown up repeatedly").

Credibility cue words that help: "peer-reviewed", "from the lab that builds the model", "independent testers", "multiple groups found similar results", "a single early study", "users report" (anecdotal).

## 5. Before and after examples

**Before (too technical):**
> The model's performance degrades as context length increases due to attention dilution, and stochastic decoding introduces variance across invocations, leading to non-deterministic outputs.

**After:**
> The more text you stuff in front of the AI, the worse it gets at keeping track of it, and it also adds a little randomness every time. That's why long, repetitive jobs can come out slightly different on each run.

**Before (too vague):**
> AI has limitations with large-scale data tasks.

**After:**
> With 2,000 rows, your agent is doing the same small job 2,000 times. Each one costs time and money, and the chance that at least one goes wrong grows. A short script handles that part perfectly; the AI is best kept for the rows that need judgment.

**Before (blaming):**
> Your prompt is poorly structured and you're overloading the context.

**After:**
> The agent is being handed the whole document at every step. That's a common setup, and it's the main reason the run is slow. The fix is to hand it just the part it needs for each step.

## 6. Final checklist

Before sending, scan the draft:

- [ ] Any equation, formula, or statistic term? Remove or translate.
- [ ] Any technical term used without a plain explanation first?
- [ ] Any abbreviation not spelled out?
- [ ] Does every cause tie back to *their* task?
- [ ] Is each cause labeled Built in / Shrinking / Setup?
- [ ] Is the bottom line understandable in thirty seconds?
- [ ] Are sources dated and described, and are uncertain claims flagged?
- [ ] Is the tone kind, calm, and free of blame?
- [ ] Could a smart friend from another field follow it without a dictionary?
