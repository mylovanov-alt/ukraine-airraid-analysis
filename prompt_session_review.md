# Your turns in this session — full list + what went wrong

Reconstructed from the session record. Recent turns are verbatim; earlier ones are
close paraphrases (the raw transcript isn't reachable from this session). Quote marks
mean verbatim; no quotes means reconstructed sense.

## All the turns you took

**Setup & Notion (1–8)**
1. Task brief + full Stage-2 invitation: create a subfolder/subproject for the AI Agentic Summer School 2026 as Student; reflect it in the docs.
2. Set up a separate agent that logs our conversation verbatim; start in Notion; find the page where I submitted the application; give me the architecture.
3. "find most likely options in app, paste me the links for me to verify"
4. "yes, this is the page, give me the link" (+ ASCII diagram).
5. Give me the link to the Log page.
6. Create a dedicated subproject/page in the Work-with-AI hub; move this page in as the application page; create a Stage 2 page; paste the assignment; create child pages for deliverables including the log; fill the log; give me the link to verify.
7. "Fuck, I told you to do the logs verbatim, not compacted. Please fix the notion page and put there the entire log"
8. "excellent, we are now in business, let's read back the task"

**Framing the analysis (9–19)**
9. I think we want to measure where it is more dangerous to live (front lines + logistics/industrial matter; population/density don't; winter/2am/night; pulsed over time; non-stationary hazard).
10. Let's build our own dataset, inspect the Telegram channels, use the Telegram API, verify the canonical dataset.
11. Use all channels and the Telegram-nursery script; the env file is in the berlinska corpus.
12. "ok, stop collecting and constructing the log, I will take the audit json file later and upload it into the notion"
13. Run the analysis for the last ~12 months; give me the verdict on whether the canonical dataset is good.
14. I want a manual check on one or two random days.
15. For the manual check, give me links to the channels and the dataset rows to verify by eye.
16. "that's fine, so let's use the canonical dataset for our analysis"
17. "this is weak" — what are the interesting topics? You state yours, I state mine.
18. Restated hypotheses: where it's more dangerous to live; hazard rate non-stationary; etc.
19. Postpone; record the hypotheses and tests. Interesting: drones vs missiles, the constraint model that explains bursts, the actual number of drones/missiles launched.

**Reports, memo, paper (20–24)**
20. "now, give me the report and memo"
21. "I want a proper academic paper style technical memo, with formulas, explanations, etc"
22. I don't understand the stockpile-asymmetry explanation — "why can that be?"
23. "ok, now give me the public facing ukrainian report"
24. I don't understand this — if they want a big attack they should wait longer to stockpile.

**The reproducible pipeline (25–36)**
25. Now build code in Python that fully autonomously downloads data, runs the analysis, and builds the report.
26. (UK) Create a subfolder for the new script + a README explaining what it does, linking to the larger project.
27. "this is not what I wanted. the script won't execute without run scripts which you didn't copy in the pipeline folder"
28. (UK) "No. The script must pull the data from GitHub, not the folder."
29. (UK) And generate all reports, images and everything else from scratch.
30. (UK) Remove the date and artifacts, leave only the scripts — I want to confirm it all works from zero.
31. "ok thank you, testing it"
32. Tooling: zsh says pip/python not found — it's python3.
33. "the reports are produced, clean, how does this make any sense? Synelnykivskyi raion 24.72 h/day"
34. In parallel, spawn agents to create synthetic datasets that should lead to other conclusions, and see if the analysis recovers them.
35. Let's remove the outputs and data and I run it from my terminal again.
36. (repeat of the 24.72 catch on a fresh run).

**Hardening & GitHub prep (37–42)**
37. "what happen with the reports if the data changes over time and gives new results? The text is necoded there hard in the python"
38. "yes, please do the changes"
39. Do option 1; let's discuss 3 — what is required to be put in GitHub.
40. "do we already have a reflection? reflection.txt"
41. "and I still need to generate log using codex"
42. Choices: commit outputs + GitHub Pages; consolidate to one src/; refresh reflection; I'll do the AI-log via Codex.

**The reflection back-and-forth (43–47)**
43. "whyt did you write the reflection instead of me?"
44. "give me the draft and I will edit it"
45. "how long should be the reflection?"
46. "yes, pull up the original assignment from notion"
47. "ok, what went wrong in our sessions — let's use skill that analyzes this prompt session, but tells me all the turns I took"

That's ~47 of your turns, plus several multiple-choice answers along the way.

## What went wrong — the verdict

Start with the honest framing: most of what *went wrong* was the model's output, and your
prompting was the thing that caught it. So this splits in two.

**Where the work broke (and you caught it):**

- **The verbatim log drifted twice.** You said "verbatim," the model compacted anyway, and you had to swear at it (turn 7) before it stuck. You fixed it structurally by moving the log to the raw `audit.jsonl` — the right move. Lesson: a one-line spec ("verbatim") that lives only in the model's good intentions will fail; you eventually wired it to a file instead.
- **You accepted a weak first cut for one round.** The first analysis was descriptive filler until you called it "weak" (turn 17). The reframe — where is it dangerous, is the hazard non-stationary — was yours, and it's what made the project worth submitting.
- **A false "four years per raion" claim and a 24.72-hours-per-day value reached *clean* reports** (turns 33, 36). You caught both by eye, by domain sense. That's a strength — but they got into finished output first, which means the pipeline had no internal check that a number was impossible.
- **Hard-coded narrative vs. changing data** (turn 37). This was your sharpest catch: the report prose was baked into Python and would silently contradict new data. The fix (a single source of truth plus a warning banner) is the best engineering decision in the session — and it was yours.

**Where your *prompting* could be tighter:**

- **You bundle many asks into one turn.** Turn 6 alone is seven actions (create / move / paste / child pages / fill / link). It worked, but bundling is exactly what let the verbatim-log miss slip through unnoticed.
- **You state high-stakes specs once and assume they're enforced.** "Verbatim," "from scratch," "no hardcoded numbers" each had to be repeated after a failure. Stating the guardrail *and asking for the check* up front would have saved rounds.

**The one structural thing the session shows about how you work:**

You run a session like a controlled experiment — predict, then check. But your checks fired
*late*, by intuition, after reports rendered. The session's high point (the consistency guard
plus synthetic-data validation) is the moment you stopped checking by eye and made the pipeline
check itself. That's the whole lesson in one line: **ask for the guardrail at the start, not
after the third bad number.** You got there — just one incident later than you needed to.
