# Research of optimization run 1: better manual texts, layout, and colours

Run 1 of 3, 2026-12-22. The owner gave 3 points. The layout of demo 3b is the best. The texts of demo 3 are better than those of demo 4. The brownish grey colours are not nice. This file gives each finding of the research, its source, and the rule of the skill that it changes. The excerpts of the sources are in `sources/run1-<slug>.txt`, each with its URL and the fetch date.

## Points of run 1

Two read-only agents compared the demos page by page.

| No | Point | Found in |
|---|---|---|
| R1-1 | A demo 4 step for a child has 14.4 words and 2.2 sentences on average. Demo 3 has 10.5 words and 1.3 sentences. Demo 4 puts a condition and a hint in a step | The text comparison of the child pages |
| R1-2 | Demo 3 has 11 child pages, and demo 4 has 9. Demo 4 puts a child task (a photo) into a step of another task | The page lists |
| R1-3 | Demo 3 has 14 domain rules in `style.md`, and demo 4 has 6. Demo 3 gives the rule and its reason on the task page | `style.md` of both demos |
| R1-4 | Demo 4 has the line "Dit geldt voor: Household in de browser" on 24 pages | The page text |
| R1-5 | Demo 3 ends 8 of 11 child pages with a help sentence for the child. Demo 4 does it on 5 of 9 | The page text |
| R1-6 | Demo 4 is better in the button labels, the alt texts, and the causes on a problem page. Keep these | The text comparison |
| R1-7 | Demo 3b has a screen plate as wide as the column, with the screen in the centre. Demo 4 has a narrow plate with an empty column beside it | Screenshots at 1440 px |
| R1-8 | Demo 4 has the word "Menu" on the phone button and the hint "Ctrl K" as two keys. The scaffold did not have them | The diff of the site sources |
| R1-9 | In the dark theme a screen of demo 4 has 66% brightness: its text is grey and dull | Review C of demo 4, the screenshots |
| R1-10 | The warm palette has cream surfaces at OKLCH hue 75 (`bg` #FFFCF8, dark `bg` #16120D). The owner calls it brownish grey | `sitetokens.py` |

## Findings

| No | Source | Advice | Rule in the skills |
|---|---|---|---|
| F1 | Wikikids, "Schrijftips" (`run1-wikikids-schrijftips.txt`) | "Maak zinnen niet langer dan twaalf woorden." Use active sentences and avoid compound sentences | DR-70 and PC-CHILD-STEP: a child step is one sentence of 12 words or fewer (R1-1) |
| F2 | Netwerk Mediawijsheid, "8 vuistregels" (`run1-mediawijsheid-kinderen.txt`) | Group 4 reads 6 words in a sentence, group 6 reads 9, and group 8 reads 12. Put new information in a new sentence. No long intro, and no opening question, because children find it patronizing | DR-70: one action and one sentence for each step, the condition in a step of its own (R1-1) |
| F3 | NN/g, "Children's UX" (`run1-nng-children.txt`) | Children skip long paragraphs of instructions, they struggle with error messages, and a text for another school grade puts them off | DR-70 and PC-CHILD-STEP for the steps, DR-64 and PC-CHILD-END for the help line on each child page (R1-1, R1-5) |
| F4 | GitHub Docs, "Best practices" (`run1-github-docs-best-practices.txt`) | "Provide initial context." "Use one idea per sentence." "Do not highlight more than 10% of the total text" | "Page content" in `manual-pages.md`: the first line gives the condition or the rule with an example (R1-3). The 10% limit is not used: in a manual each UI label is bold (see "Not used") |
| F5 | Mailchimp, "Writing for Accessibility" (`run1-mailchimp-accessibility.txt`) | "Put the most important information first." Make true lists. Use descriptive text, not "click here" | DR-68 and PC-REPEAT: a line that fits every page says nothing first (R1-4) |
| F6 | GitLab, "Troubleshooting" topic type (`run1-gitlab-troubleshooting.txt`) | "If a page has five or more troubleshooting topics, put those topics on a separate page." With more causes, use a table | DR-69 and PC-STILL: 4 items or fewer under "Lukt het nog niet?" (R1-6) |
| F7 | iFixit, "Create a Troubleshooting Page" (`run1-ifixit-troubleshooting.txt`) | The title is the symptom that the user sees. Each heading is a cause, with the solution under it | DR-69 and "Page content": a symptom title and one heading for each cause |
| F8 | INSTRKTIV on IEC/IEEE 82079-1:2019 (`run1-instrktiv-82079.txt`) | Step instructions have "preliminary information, instructional steps, and completion information". Use consistent terms | "Page content": the end of a task has a result line, then the route when it fails (R1-5) |
| F9 | NN/g, "Help and Documentation" (`run1-nng-help-docs.txt`) | Help gives concrete steps for the task of the user, and more than the obvious information | "Page content": each child task gets its own page, and the domain rules give the facts that are not obvious (R1-2, R1-3) |
| F10 | GOV.UK step by step navigation (`run1-gov-uk-step-by-step.txt`) | A step holds only the context that the reader must have before the action, or the conditions of the task | DR-70: a hint goes out of the step (R1-1) |
| F11 | digital.gov plain language (`run1-digital-gov-plain.txt`) | Active voice, present tense, no hidden verbs | Already in `language.md`: no change |
| F12 | Direct Duidelijk (`run1-direct-duidelijk.txt`) and vet-simpel (`run1-vet-simpel-jip.txt`) | Write as you talk to the reader, with an example for a hard topic, and with no patronizing tone | "Page content": a rule with a concrete example (R1-3). The help sentence is in the words of the child (PC-HELP-SAME) |
| F13 | Radix Colors, "Composing a palette" and "Understanding the scale" (`run1-radix-composing.txt`, `run1-radix-scale.txt`) | A neutral grey "will work well with any hue". A tinted grey is subtle. "Be careful when using saturated grays for your app background, especially in dark mode." White for the light app background | NEUTRAL in `sitetokens.py`: the page surfaces have an OKLCH chroma of 0.011 or less (R1-10) |
| F14 | IBM Carbon, "Color" (`run1-carbon-color.txt`) | The backgrounds are #FFFFFF and #F4F4F4 in light, and #161616 and #262626 in dark, with each layer one step lighter and few other colours | The new neutrals: light `bg` #FDFDFF and `surface` #F4F6FB, and dark `bg` #101214, `surface` #191B1E, `sunken` #212327, one step lighter each (R1-10) |
| F15 | Starlight, "CSS and Styling" (`run1-starlight-css.txt`) and Tailwind colours (`run1-tailwind-colors.txt`) | The Starlight theme grey has chroma 0.016 at hue 270. The Tailwind grey-50 is oklch(98.5% 0.002 247) | The light `bg` has chroma 0.002, the dark roles 0.006 to 0.009 (R1-10) |
| F16 | Refactoring UI, notes (`run1-refactoring-ui-notes.txt`) | "warm greys => saturate with yellow", "cool greys => saturate with blue", "neutral greys => 0 saturation" | The cause of the brown look: the warm design saturated the greys with yellow (hue 75). The new default tints the greys with the accent hue, near zero (R1-10) |
| F17 | Primer (`run1-primer-color.txt`), Atlassian (`run1-atlassian-color.txt`) | Neutral backgrounds, with one accent for links, selection, and focus | One accent, and `border-strong` for the border of a control (3:1) |
| F18 | WCAG 2.2, "Understanding SC 1.4.11" (`run1-wcag-non-text.txt`) | A visual cue with meaning has 3:1 or more, with no rounding (2.999:1 fails) | `border-strong` has 3:1 or more on `bg` and on `surface`. `--format report` prints each pair with two decimals (R1-10) |
| F19 | web.dev, "prefers-color-scheme" (`run1-web-dev-dark.txt`) | A dark theme uses a light text that is not pure white, against glow, and it dims the images | Dark text #E9EBEF, not white, and the screen in dark at 85% brightness, a value between glare and dull (R1-9) |

## Owner feedback during run 1

The owner added a rule through another session: overview before detail. A reference page first explains the parts (each role with its goal), and then the matrix that combines them (the roles for each work process). The owner found the other order illogical. DR-71 in `doc-rules.md` and "Page content" in `manual-pages.md` give the rule.

The check is PC-ORDER in `pagecheck_voice.py`, with a test. It finds a term in a table or a section that only a later section explains. On demo 3 it gives 4 warnings on the explanation page "Klussen en beloningen", and on demo 4 none.

## Owner feedback 12 to 16

The owner sent 5 more points through the coordinator. Each is a rule, and 4 have a check:

| No | Point | Rule and check |
|---|---|---|
| 12 | The signs of an illustration go into the alt text, with no AI line under an image | DR-72, PC-CAPTION |
| 13 | A status note says only what the reader needs, with no design dates or version history | DR-73, PC-HISTORY |
| 14 | The manual takes the reader along: the why before the how, from part to part | "Page content" of `manual-pages.md`, checked by the text reviewer |
| 15 | Friendly, specific titles | DR-74, PC-TITLE-VAGUE |
| 16 | The start page has one heading for each main topic, with a summary and a link | "Start page" of `manual-pages.md`, PC-START-TOPIC, and the topic parts of `scaffold.py` |

## Not used

- The 10% bold limit of GitHub Docs (F4). A manual shows each UI label in bold (`label_markup` = bold). A child page with 3 labels in 30 words already has 10%. The limit gives noise.
- The text-wrap balance of demo 3b on the previous and next cards. `sections.css` turned it off on purpose: a balanced title breaks too early. This was a fix of an earlier round, so the design log keeps it.
- The Material Design and Apple HIG pages on dark mode gave no text to the fetch tool (a page that needs JavaScript). ISO and the PDF of tekom on 82079-1 were not readable. The summary of INSTRKTIV stands in for them, and it is a secondary source.
- The GOV.UK writing guidelines moved, and the new pages gave 404. Earlier runs used the GOV.UK design system.

## Check of the new rules on the two demos

`pagecheck.py` with the new rules, on the pages of demo 3 and demo 4 (warnings and errors of the new rules only):

| Rule | Demo 3 | Demo 4 | Meaning |
|---|---|---|---|
| PC-CHILD-STEP | 18 | 32 | Demo 3 has shorter child steps |
| PC-CHILD-END | 3 | 4 | Both miss help lines |
| PC-REPEAT | 5 | 2 | Both have filler |
| PC-ALT | 64 | 0 | Demo 4 has the better alt texts (keep) |
| PC-IMG-SAME | 15 | 0 | Demo 4 shows each image once (keep) |
| PC-STILL | 0 | 4 | Demo 4 has long "still stuck" lists |

So the rules point at the parts where demo 3 is better, and they keep the parts where demo 4 is better.
