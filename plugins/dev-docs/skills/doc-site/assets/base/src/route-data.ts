// Route middleware (doc-site):
// - a page with status: draft keeps out of the sidebar, unless the build sets DOCS_SHOW_DRAFTS=1
//   (the screenshot set of the visual review);
// - a link of plan.md (nav.json "planned") without a page yet gets no sidebar entry, so a new site
//   has no dead link;
// - previous and next stay inside the pages of one reader: a page for a child never leads to a
//   page for a parent (nav.json "readers": the sidebar groups of reader child);
// - the tab title of the start page is the site title once, not "Title | Title";
// - a page with fewer than 3 h2 headings has no table of contents, at each width: a rail or a
//   disclosure with one or two entries adds nothing (visual review of demo 3).
import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { getCollection } from 'astro:content';
import nav from './nav.json';

type Entry = { type: string; label: string; href?: string; isCurrent?: boolean; entries?: Entry[] };
type Nav = { readers?: Record<string, string>; planned?: string[] };

const showDrafts = process.env.DOCS_SHOW_DRAFTS === '1';
const { readers = {}, planned = [] } = nav as Nav;
const plannedSet = new Set(planned);
let pages: Map<string, boolean> | undefined;

async function pageMap(): Promise<Map<string, boolean>> {
	if (!pages) {
		const all = await getCollection('docs');
		pages = new Map(all.map((page) => [
			`/${page.id.replace(/(^|\/)index$/, '')}/`.replace(/\/+/g, '/'),
			(page.data as { status?: string }).status === 'draft',
		]));
	}
	return pages;
}

function prune(entries: Entry[], keep: (href: string) => boolean): Entry[] {
	return entries
		.map((entry) => (entry.type === 'group' && entry.entries ? { ...entry, entries: prune(entry.entries, keep) } : entry))
		.filter((entry) => (entry.type === 'link' ? keep(entry.href ?? '') : (entry.entries ?? []).length > 0));
}

function flatten(entries: Entry[], reader: string, out: { link: Entry; reader: string }[]) {
	for (const entry of entries) {
		if (entry.type === 'link') out.push({ link: entry, reader });
		else if (entry.entries) flatten(entry.entries, readers[entry.label] ?? reader, out);
	}
	return out;
}

export const onRequest = defineRouteMiddleware(async (context) => {
	const route = context.locals.starlightRoute;
	const map = await pageMap();
	const base = import.meta.env.BASE_URL;
	const locale = route.locale ? `/${route.locale}` : '';
	route.sidebar = prune(route.sidebar as Entry[], (href) => {
		const path = href.slice(base.length - 1).replace(locale + '/', '/');
		const draft = map.get(locale + path) ?? map.get(path);
		if (draft === undefined) return !plannedSet.has(path);
		return showDrafts || !draft;
	}) as typeof route.sidebar;
	const flat = flatten(route.sidebar as Entry[], 'adult', []);
	const at = flat.findIndex((item) => item.link.isCurrent);
	if (at >= 0) {
		const own = flat[at].reader;
		const before = flat.slice(0, at).reverse().find((item) => item.reader === own);
		const after = flat.slice(at + 1).find((item) => item.reader === own);
		route.pagination = { prev: before?.link, next: after?.link } as typeof route.pagination;
	}
	// Site fix of run 2b: a fallback page (a page that is not translated yet) shows the source text. It stays out
	// of the search index of its language, so a search in English finds only English pages (site-rules.md, A36).
	if ((route as { isFallback?: boolean }).isFallback) {
		route.entry = { ...route.entry, data: { ...route.entry.data, pagefind: false } } as typeof route.entry;
	}
	const heads = (route.toc?.items ?? []).filter((item) => item.slug !== '_top').length;
	if (route.toc && heads < 3) route.toc = undefined;
	const title = route.head.find((item) => item.tag === 'title');
	if (title && typeof title.content === 'string') {
		const [page, site] = title.content.split(' | ');
		if (site && page === site) title.content = page;
	}
});
