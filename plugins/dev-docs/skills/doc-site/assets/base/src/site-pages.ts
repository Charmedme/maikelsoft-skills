// The routes of the pages that the build has, for the components that link to a page of plan.md or
// index.md before the page exists (the 404 page and the start page cards: defect S1 of demo 2), and the
// sections of nav.json with their overview routes (the breadcrumb, the overview pages, the start page).
import { getCollection } from 'astro:content';
import nav from './nav.json';

export type Section = {
	label: string;
	href: string;
	tone: number;
	icon: string;
	small: boolean;
	child?: boolean;
	translations?: Record<string, string>;
	links: { label: string; link: string }[];
};

let routes: Set<string> | undefined;

/** The route of each page of the docs collection: /klusjes/een-klusje-maken/, /en/... */
export async function pageRoutes(): Promise<Set<string>> {
	if (!routes) {
		const all = await getCollection('docs');
		routes = new Set(all.map((page) => `/${page.id.replace(/(^|\/)index$/, '')}/`.replace(/\/+/g, '/')));
	}
	return routes;
}

/** The sections of plan.md (nav.json "groups"). Empty without plan.md. */
export function sections(): Section[] {
	return ((nav as { groups?: Section[] }).groups ?? []).filter((s) => s.links.length > 0);
}

/** True when a link goes to another site, or to a page or an overview page that the build has. */
export async function exists(href: string): Promise<boolean> {
	if (/^(https?:|mailto:|tel:|#)/.test(href)) return true;
	const base = import.meta.env.BASE_URL.replace(/\/$/, '');
	const path = href.slice(href.startsWith(base) ? base.length : 0).split('#')[0];
	const local = path.endsWith('/') ? path : path + '/';
	const all = await pageRoutes();
	if (local === '/' || all.has(local)) return true;
	const plain = local.replace(/^\/(nl|en)\//, '/');
	return all.has(plain) || sections().some((s) => !s.small && s.href === plain && overviewNeeded(s, all));
}

/** A section gets a generated overview page when it has 2 or more pages and its route has no page. */
export function overviewNeeded(section: Section, all: Set<string>): boolean {
	return !section.small && !all.has(section.href) && section.links.some((l) => all.has(l.link));
}
