# Testing a skill

Test before you write long text. A skill without a test is a guess.

## Contents

- What to test
- Prompt tests
- Assertions
- Trigger tests
- Compare versions
- Results table

## What to test

Two things: does the skill make the output better, and does it trigger at the right time.

## Prompt tests

1. Write 3 prompts a real person types. Use different sizes: one short, one with detail, one with a trap (a missing fact, a bad input).
2. Run each prompt 3 times with the skill (variant A) and 3 times without it (baseline). One separate agent in a fresh session for each run. The context of the work on the skill hides the gaps in its text.
3. Use the same tools and the same input files for all runs.
4. When the human can answer, the agent must stop at the first question. When no human is there, the agent makes a choice and says which.
5. Run the tests on the smallest and the largest model that the users have, for example Haiku and Opus. A text that works on one model can fail on another.

If the baseline is as good as the skill, the skill adds nothing. Cut it or change it.

## Assertions

Each assertion is a yes or no question about the output.

- **Check**: a script decides. Example: `skillcheck.py` shows 0 errors. Use scripts for everything that a script can decide.
- **Judge**: one grader agent decides with a written question. Example: "Did the agent ask all questions in one message?" The grader sees the output, the question, and the input files that it needs to check a fact. It does not see which variant made the output. A grader without the input files passes an output that only looks correct.

Write 4 to 8 assertions per prompt. Avoid vague ones ("is good"). A passing result for a bad output means the assertion is weak: fix it.

Check the assertions with a control run: score an empty output, or an output that does nothing. Each assertion must fail on it. An assertion that passes in each run of the baseline and of the skill measures nothing: replace it.

## Trigger tests

1. Write about 20 queries: 8 to 10 that must trigger the skill, and 8 to 10 that must not. Make most "must not" queries near-misses: they use the same words, but they need something else. Example: for `build-skill`, "write a README" is far. "Add a rule to my CLAUDE.md" is a near-miss.
2. Put about 60% of the queries in a train set and 40% in a validation set. Mix the two kinds in each set.
3. Run each query 3 times. Best: run the agent with the skill installed, and see if it calls the Skill tool. `claude plugin eval` does this with a `tool_used: Skill` grader. Without that, give a cheap agent (Haiku) the list of skill names and descriptions, and one query. Ask which skill it picks, or none.
4. A query passes when the result is correct in more than half of its runs.
5. Change the description only for a failure in the train set. If a "must trigger" query fails, add the words of the user from that query. If a "must not" query triggers, make the description narrower.
6. Keep a change only when the validation set does not get worse. A change that fixes one train query and breaks a validation query is overfitting: drop it.

## Compare versions

Change one thing between versions. Run the same prompts again. Compare the pass rate for each assertion, not only the total.

Stop when two versions in a row give the same result, or when all assertions pass 3 of 3.

## Results table

Show this table to the human:

| Assertion | Baseline | v1 | v2 |
|-----------|----------|----|----|
| Asks questions in one message | 0/3 | 2/3 | 3/3 |
| `skillcheck.py` 0 errors | 1/3 | 3/3 | 3/3 |
| Trigger: train set | - | 9/12 | 12/12 |
| Trigger: validation set | - | 7/8 | 8/8 |
| Prompts with 3 of 3 runs passed (pass^3) | 0/3 | 1/3 | 3/3 |

The last line shows the reliability: a prompt counts only when all its runs pass. Give it next to the pass rate.

Add one line for each change you made between versions and why.
