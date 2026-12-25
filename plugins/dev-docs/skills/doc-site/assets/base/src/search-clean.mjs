// The search step of the site search box (src/pagefind-ui.mjs): it replaces a synonym with its term and
// drops the stop words of the page language. words is src/search.json. When each word is a stop word,
// the search stays as the reader typed it. No import, so a test runs it with node.
export function clean(term, lang, words) {
	const code = (lang || 'en').slice(0, 2);
	const stop = new Set(words?.stop?.[code] ?? []);
	const synonyms = words?.synonyms?.[code] ?? {};
	let text = ` ${term.toLowerCase().replace(/[?!.,;:]+/g, ' ').replace(/\s+/g, ' ').trim()} `;
	for (const [word, target] of Object.entries(synonyms).sort((a, b) => b[0].length - a[0].length)) {
		text = text.split(` ${word.toLowerCase()} `).join(` ${target.toLowerCase()} `);
	}
	const kept = text.trim().split(' ').filter((word) => word && !stop.has(word));
	return kept.length ? kept.join(' ') : term;
}
