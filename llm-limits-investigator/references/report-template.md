# Report Template

Use this structure for the final investigation report. Write in Markdown. Follow `plain-language-guide.md` for tone and wording.

## Length and depth

- **Default:** about 900 to 1,800 words. Long enough to be useful, short enough to read in one sitting.
- **Narrow question** (one task, one likely cause): shorter, about 500 to 900 words. Skip sections that don't apply.
- **Broad pipeline with several problems:** up to roughly 2,500 words; keep the bottom line short and let the sections carry the detail.
- Don't pad. If a section has nothing real to say, drop it.

## Structure

```markdown
# Why [the task, in the user's words] is hard for your AI agent

**As of [Month Year]** · Based on [n] sources checked

## The short answer
3 to 5 sentences. What is going wrong, whether it can be fixed, and the single best
next step. Written so a busy reader could stop here and still act.

## What I looked at
2 to 4 sentences: what the task is, what I understood of the setup (the files, steps,
tools, and numbers they shared), and any assumptions I made. Mention what is already
working well.

## What's going wrong
Rank the 2 to 4 main causes, most important first. For each cause:

### 1. [Plain name of the cause]
**Status:** Built in | Shrinking | Setup · **Confidence:** High | Medium | Low

- **What's happening:** plain-language explanation with one analogy.
- **How it shows up in your task:** specific link to their steps, files, and numbers.
- **What the evidence says:** one to three sentences with the key finding, who found it,
  and when. Flag if anecdotal, contested, or old.

## Can it be fixed?
| Cause | Can it be solved? | The way around it |
|---|---|---|
| ... | Built in: work around it / Shrinking: may get easier / Setup: fix now | ... |

One short paragraph on the overall verdict: which parts are fixable today, which are
limits to design around, and which may improve with newer models.

## Best ways forward
Two to four options, ranked by payoff versus effort. For each: what to change, what you
gain, what it costs or risks, and who can do it (you, or a developer).

### Option A: [Quick win]
### Option B: [Proper redesign]
### Option C: [Rethink the approach] (include when it fits)

**Recommended next step:** one clear action, plus a cheap way to test whether it worked
(for example, try it on 10 items and compare time, usage, and mistakes before and after).

Where useful, show the redesign as a simple before/after of the steps:

Before: AI does everything → [steps]
After: Software does [steps]; AI does only [steps]; person checks [steps]

## What the community is doing
Short list of current approaches that practitioners and AI labs are using for this kind
of problem, each tagged as **well-established**, **promising but young**, or **anecdotal**.
Mention any active debate. Name the ideas in plain words with the technical term in
parentheses so the user can search for more.

## What I'm not sure about
Honest list of open questions, disputed findings, things I couldn't verify, and ways
the picture might change with newer models. Include anything that depends on the
specific model or tool the user is running.

## Sources
For each: **Title**, publisher or authors, date. Type (research paper, AI lab post,
documentation, practitioner write-up, forum). One line on what it supports.
Group as: Research and lab sources · Documentation · Community and anecdotal.

## Words I used (optional)
Two to five technical terms the user may meet elsewhere, each in one plain sentence.
Include only if the report used terms worth knowing.
```

## Notes on each part

- **The short answer:** Write this last. Make sure it names the real cause(s) in everyday language and says whether the problem is solvable. Avoid vague endings like "there are several factors".
- **Status labels:** Built in = comes from how the technology works; design around it. Shrinking = improving with newer models; don't over-engineer. Setup = comes from how the task is arranged; fix now.
- **Confidence:** High = several solid sources agree and it fits the user's situation. Medium = good evidence but uncertain fit, or fewer sources. Low = mostly inference or conflicting evidence. Say why in a clause.
- **Evidence lines:** Paraphrase. Include the date. If the finding is from older models, say so and note whether newer evidence agrees.
- **Options:** Concrete beats generic. "Have the AI write a short script that does the totals, and read only the script's output" beats "use tools".
- **Community section:** Distinguish what's proven from what's trending. Don't claim a technique is standard unless sources show it is.
- **Not sure section:** This builds trust. Don't skip it.
- **Sources:** Only sources actually used. No invented titles or dates. If a source's date is unclear, say so.

## If the user wants a quick answer

When the user asks something short ("can AI count words reliably?"), give a compact version: the direct answer, a two- or three-sentence reason, the best workaround, one or two sources, and an offer to go deeper. Do not produce the full template for a small question.

## Saving the report

Present in the chat as Markdown. If the user asks for a saved copy, write a `.md` file, and use another format only if they request it.
