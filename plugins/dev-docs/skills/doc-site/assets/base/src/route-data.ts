// Route middleware: a page with status: draft keeps its badge, but gets no sidebar entry
// (concept 3.1). For the screenshot set of the visual review, build with DOCS_SHOW_DRAFTS=1.
import { defineRouteMiddleware } from '@astrojs/starlight/route-data';
import { getCollection } from 'astro:content';

type Entry = { type: string; href?: string; entries?: Entry[] };

const showDrafts = process.env.DOCS_SHOW_DRAFTS === '1';
let drafts: Set<string> | undefined;

async function draftPaths(): Promise<Set<string>> {
	if (!drafts) {
		const pages = await getCollection('docs', ({ data }) => (data as { status?: string }).status === 'draft');
		drafts = new Set(pages.map((page) => `/${page.id.replace(/(^|\/)index$/, '')}/`.replace(/\/+/g, '/')));
	}
	return drafts;
}

function prune(entries: Entry[], hidden: Set<string>, base: string): Entry[] {
	return entries
		.map((entry) => (entry.type === 'group' && entry.entries ? { ...entry, entries: prune(entry.entries, hidden, base) } : entry))
		.filter((entry) => (entry.type === 'link' ? !hidden.has((entry.href ?? '').slice(base.length - 1)) : (entry.entries ?? []).length > 0));
}

export const onRequest = defineRouteMiddleware(async (context) => {
	if (showDrafts) return;
	const route = context.locals.starlightRoute;
	route.sidebar = prune(route.sidebar as Entry[], await draftPaths(), import.meta.env.BASE_URL) as typeof route.sidebar;
});
