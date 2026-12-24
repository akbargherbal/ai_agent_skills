# Research Playbook

How to find and judge evidence for this kind of investigation. The audience wants "what is actually true, based on credible sources", not a confident-sounding summary. In a field full of hype and fast change, the research itself is a big part of the value you provide.

## Contents

1. Principles
2. Source quality tiers
3. Search strategy
4. Reading and verifying
5. Handling contested or fast-moving findings
6. Researching the community's approaches
7. Recording sources
8. Quoting and copyright
9. If search is unavailable

## 1. Principles

- **Memory is a starting point, not a source.** Anything you plan to state as fact about research findings, model abilities, or current practices should be checked against something you actually retrieved.
- **Match the claim to the evidence.** A benchmark result is not a real-world guarantee. A single blog post is not a consensus. A study of one model is not about "all AI".
- **Date everything.** A limit reported two years ago may have shrunk. A "breakthrough" announced last week may be unproven. Always tell the user how recent the evidence is.
- **Prefer primary sources.** Read the paper or the lab's own post, not a news article summarizing a tweet about it.
- **Look for disagreement.** If you only find sources that agree, search once more specifically for critiques, replications, or counterexamples.

## 2. Source quality tiers

**Tier 1: strongest**
- Peer-reviewed or well-regarded preprint papers (arXiv, major conference proceedings) with clear methods, from established research groups.
- Research posts, engineering blogs, and technical reports from AI labs and companies that build and operate these systems (Anthropic, OpenAI, Google DeepMind, Meta, Microsoft Research and similar). These are valuable for how real agents are built and what the builders have learned, though they can be selective about what they show.
- Independent evaluators and benchmark groups with transparent methods (such as METR, Epoch AI, university labs).
- Official product documentation for the specific model or tool the user is using.

**Tier 2: useful, check carefully**
- Documentation for frameworks and tools (agent frameworks, libraries).
- Reputable technical journalism and well-known practitioners who show their evidence (experiments, code, data).
- Conference talks and detailed case studies from teams that built something and report measurements.

**Tier 3: anecdotal, label as such**
- Forum threads, GitHub issues, Reddit, social media posts, user reviews. Excellent for learning what real users run into and what workarounds people try. Not proof of anything on their own. Say "users report..." and not "it is true that...".

**Handle with suspicion**
- SEO listicles, undated pages, content with no named author, "10 prompts that fix everything".
- Vendor marketing that claims large improvements without explaining how they were measured.
- Strong claims ("AI can never...", "AI will soon do everything...") without evidence.
- Pages that appear AI-generated and cite things you cannot find.

## 3. Search strategy

Search each hypothesis from three angles, plus a fourth for the user's setting:

1. **The mechanism (why):** short plain queries plus the problem name. Examples: "LLM counting characters tokenization", "long context accuracy degrades research", "LLM self-correction without external feedback", "why language models hallucinate".
2. **The evidence (how bad / how measured):** add words like "benchmark", "study", "evaluation", "paper", and the year.
3. **The fixes (what do people do):** "reduce token usage agents", "LLM agent bulk processing pattern", "tool use calculator LLM", "agent context engineering", "workflow vs agent".
4. **The user's own setting:** the model or tool name plus the task. Examples: "[tool name] context window limit", "[tool name] PDF table extraction accuracy", "[framework] agent loops token cost".

Practical tips:
- Keep queries short and specific; reformulate rather than repeating the same one.
- Search for the *task* in plain terms too, not just the technical limitation: "extract data from scanned invoices with AI accuracy", "AI scheduling employees shifts constraints".
- Use today's date to judge recency. Add the current year to queries about "latest" or "current" approaches.
- After finding a promising result, fetch the page and read the part that matters. Search snippets are too thin to build a claim on.
- Watch for the relevant name changes: concepts get renamed quickly (for example, ideas now called "context engineering" appeared earlier under other names). Try alternate terms if results look thin.

Scale to the job: a narrow question deserves roughly a handful of searches; a broad one with several causes deserves more, with each cause researched separately rather than in one muddled query.

## 4. Reading and verifying

Before including a claim, ask:

- Did I read it in the source, or am I recalling it? (If recalled, verify or drop it.)
- Does the source actually say this, or something nearby?
- What exactly was tested? (Which models, what task, what size, when?) Does it apply to the user's situation?
- Is the effect large and consistent, or small and in one setup?
- Has anyone replicated or challenged it?

For numbers: only include a figure if it is in the source and genuinely helps. Prefer plain descriptions ("accuracy fell noticeably as the text got longer") over statistics. When a number is useful, use a simple one the audience can grasp ("roughly half") and name the source.

## 5. Handling contested or fast-moving findings

Some of the most-cited findings in this area are disputed (for example, studies on how reasoning models behave on puzzles of increasing size have drawn serious methodological critiques). When you meet one:

- Report that it is debated, and why, in a sentence or two.
- Separate "what the study measured" from "what people concluded from it".
- Lean on findings that several independent sources agree on, and flag the rest as less certain.
- Say what would change the picture (a new model generation, a different test).

When the evidence is thin: say "I did not find strong evidence either way" rather than smoothing it over. The user would rather know where the edges are.

## 6. Researching the community's approaches

The user wants to know what others are doing about the problem. Look for:

- **AI lab guidance** on building agents, writing tools, managing context, and controlling cost (engineering blogs and documentation).
- **Open-source projects and frameworks** designed to address the issue (note what problem each solves, and maturity).
- **Practitioner write-ups** with real measurements: before-and-after token use, speed, accuracy.
- **Emerging patterns** and the names they go by now, which change quickly. Ask: what do people currently call this? What has become standard practice? What is fading?
- **Active debates**: for example, whether to use one flexible agent or a fixed workflow with AI at certain steps.

Clearly label which items are well-established practice, which are promising but young, and which are anecdotal.

## 7. Recording sources

Keep a running list while researching so the final report can cite accurately:

- Title, author or organization, publication date (or "undated" if missing).
- Type (paper, lab post, documentation, practitioner blog, forum).
- What it supports in one line.
- Any caveat (single model, vendor-authored, preprint not yet reviewed).

Only list sources you actually used. Do not pad.

## 8. Quoting and copyright

Write findings in your own words. If exact wording matters, use a very short quoted phrase and attribute it. Do not reproduce paragraphs or long passages, and do not mirror an article's structure line by line. Summarize, then point to the source so the user can read it.

## 9. If search is unavailable

State this at the top of the report. Then:

- Present explanations as general understanding, not verified findings.
- Name the kinds of sources the user should look for (for example, "AI labs' engineering blogs on context management") but do not invent specific titles, dates, or numbers.
- Offer to redo the investigation once search is enabled.
