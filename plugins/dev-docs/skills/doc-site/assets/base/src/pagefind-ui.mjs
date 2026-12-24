// The search UI of the site: the Pagefind UI of Starlight with a processTerm step (vite alias in
// astro.config.mjs). Pagefind finds a page only when it has each word of the search, so a whole question
// ("waarom krijg ik geen punten") found nothing (review B of demo 2). Before the search, clean()
// replaces a word that the set does not use with its term (search.json "synonyms", from the column
// banned of the Terms table of style.md) and drops the question words of the page language
// (search.json "stop"). B17 of sitebrowse.py types whole questions and synonyms into this search box.
import { PagefindUI as Base } from '@pagefind/default-ui/npm_dist/mjs/ui-core.mjs';
import words from './search.json';
import { clean } from './search-clean.mjs';
import site from './site.json';

// A manual shows one result for each page, without the sub-results of its headings: the headings of a
// manual repeat on each page ("Stappen", "Controleren of het werkt"), so 3 or 4 rows for each page filled
// a phone screen (review B of run 1). Developer docs keep the sub-results of their specific headings.
// Each result row shows the path of its page (the meta value "path" of Breadcrumb.astro) above its snippet, so
// two pages with one title differ in the list (B7). The path goes out of the metadata list, which shows the key.
const escape = (text) => String(text).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

function withPath(result) {
	const path = result?.meta?.path;
	if (!path) return result;
	const { path: _, ...meta } = result.meta;
	const line = `<span class="ds-result-path" data-ds-result-path>${escape(path)}</span> `;
	return { ...result, meta, excerpt: line + result.excerpt };
}

export class PagefindUI extends Base {
	constructor(opts) {
		const sub = site.profile === 'developer' ? opts.showSubResults : false;
		const own = opts.processResult;
		super({ ...opts, showSubResults: sub, processTerm: (term) => clean(term, document.documentElement.lang, words),
			processResult: (result) => withPath(own ? own(result) ?? result : result) });
	}
}
