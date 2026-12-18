# AlgoArena

Exam practice judge built for VIT Bhopal CAT1 preparation.

## Sections

- **Coding — 61** DSAA problems with an in-browser editor (Judge0 execution)
- **MCQ — 50** concept questions
- **Solutions — 128** worked solutions
- **Java Coding — 56** famous pen-and-paper / HackerRank-style problems,
  4 per topic across Module 1-2, each with step-by-step logic and loop traces
- **Predict Output — 56** famous output-prediction snippets, each with a
  numbered trace showing variable changes and the trap being tested

All 112 Java programs were compile-checked on JDK 21 and their sample
outputs verified against real runs.

## Run

Open `index.html` in a browser, or serve the folder statically.
Solutions data is fetched from the deployed AlgoArena data host.

## Data

- `data/java-coding.json` — Java coding questions, code, logic, samples
- `data/java-output.json` — predict-output snippets, outputs, traces
- `scripts/add_java.py` — injects the Java sections into `index.html`
