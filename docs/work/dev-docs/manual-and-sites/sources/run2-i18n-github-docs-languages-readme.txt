URL: https://raw.githubusercontent.com/github/docs/main/src/languages/README.md
Fetched: 2026-12-22

Excerpt:
"Content is authored in English." "Periodically, translators grab newly authored English content and translate it." Mix of machine and human translators.
"When a translated page is requested, we check for key rendering errors (e.g. corrupt Liquid syntax) and can fall back to the English equivalent if needed."
"Translations are always delayed and, at best, are updated once a day. So we need the ability to serve content that's been newly introduced but has not yet been translated." A new English page is loaded under every language URL at once.
Fallback is per part: "a Japanese translation might have a perfectly good title ... but the Liquid within the intro ... could be broken. In that case, you'll get a Japanese title, English intro, and Japanese body."
"If the English URL returns 200 OK, the translated URL also returns 200 OK." "If the English URL returns 301, the translated URL also returns 301." (redirects are mapped from English, independent of language)
"Translations depend on the same global store of asset images as the English content. Translation repos contain only content/ and data/ directories, but no assets/." Translated pages keep the English images.
Supported: Spanish, Japanese, Portuguese, Chinese, Russian, French, Korean, German.

Advice:
doc-site: same URL structure for every language (english URL 200 => translated URL 200); a renamed or removed source page redirects in all languages. Check: set of slugs per language is a subset of the source slugs; no orphan page in a target language.
doc-manual: images shared across languages only if they have no text; else per-language copy. Fallback = show the source text, never an empty page.
