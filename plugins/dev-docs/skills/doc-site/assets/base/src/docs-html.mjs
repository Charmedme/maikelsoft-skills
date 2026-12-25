// Astro integration of the docs site (doc-site). After the build it rewrites the HTML of each page
// in dist/, so it works with each Markdown processor of Astro and needs no script in the browser:
// - an HTML comment of the source (a TODO, an OPEN note) never reaches the reader (check A10). The comment
//   of a missing screen (doc-contract.md: <!-- TODO: screen: <what the step shows> (OPEN-n) -->) becomes a
//   visible placeholder "Schermbeeld volgt" ("Screen image to come") with what the step shows, so a reader
//   of the preview sees that the image is missing. sitecheck.py --release fails on it (A10);
// - a relative link to a source file (../taken/x.md#a) becomes the route of that page (/taken/x/#a),
//   because Starlight does not change such a link (defect S5 of demo 2);
// - the first image of the page text loads eager, not lazy (check A5);
// - an image alone in a paragraph becomes a figure: its title is the caption, and a raster image
//   (a screen) gets a frame and a zoom button (site-rules.md, section 6). A file name with -2x (the
//   crop helper writes it at device scale 2) shows at half its pixel size with the density descriptor
//   2x, so it is sharp. A screen higher than 416 px (352 px on a page for a child) gets the width and
//   height of that height, so width and height always give the shown size: the page keeps the space of
//   a lazy image before it loads (no layout shift). A tall screen (higher than 1.25 times its width)
//   gets ds-figure--tall;
// - an image on the line right under a list step (no blank line) stands in the li, not in a p: it
//   becomes the same figure (defect D14 of demo 3), so each form of page-types.md gives a screen figure;
// - two images in one paragraph, the second with -dark in its name, are a screen pair: the site
//   theme selects the file;
// - a diagram of diagram.py in Markdown (<name>-narrow-light.svg) becomes the picture pair of the
//   Figure component: the build copies the dark and the wide files next to it (defect S6 of demo 2);
// - each table of the page text goes into a labelled scroll box. A table of 3 or more columns gets
//   the column name on each cell, and the cell text in one element, so that it shows as a stack of
//   cards in a content area under 36rem and a bold word stays in its line (review A of demo 2, N3).
import { copyFile, mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync, readFileSync } from 'node:fs';
import { basename, dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const RASTER = /\.(png|jpe?g|webp|avif|gif)(\?|"|$)/i;
const plain = (html) => html.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
const attr = (value) => value.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
const get = (tag, name) => tag.match(new RegExp(`\\s${name}="([^"]*)"`))?.[1];
// The comment of a missing screen (doc-contract.md). "scherm" is the Dutch form of the same comment.
const TODO_SHOT = /<!--\s*TODO:\s*(?:screen|scherm)\s*:\s*([\s\S]*?)\s*(?:\((OPEN-\d+)\))?\s*-->/gi;
const MAX_HEIGHT = { adult: 416, child: 352 };  // 26rem and 22rem: a phone screen does not fill the page

function table(match) {
	const head = [...(match.match(/<thead[\s\S]*?<\/thead>/i)?.[0] ?? match).matchAll(/<th\b[^>]*>([\s\S]*?)<\/th>/gi)]
		.map((m) => plain(m[1]));
	let out = match;
	if (head.length >= 3) {
		out = out.replace(/<tbody\b[^>]*>[\s\S]*?<\/tbody>/i, (body) => body.replace(/<tr\b[^>]*>[\s\S]*?<\/tr>/gi, (row) => {
			let i = 0;
			return row.replace(/<td\b([^>]*)>([\s\S]*?)<\/td>/gi,
				(_, attrs, cell) => `<td data-label="${attr(head[i++] ?? '')}"${attrs}><span class="ds-cell">${cell}</span></td>`);
		}));
	}
	const kind = head.length >= 3 ? 'ds-table--stack' : 'ds-table--scroll';
	const label = attr(head.join(', ').slice(0, 120) || 'Tabel');
	return `<div class="ds-table ${kind}" role="region" tabindex="0" aria-label="${label}">${out}</div>`;
}

/** Half the width and height of an image of device scale 2 (-2x or @2x in the file name), with the
 * density descriptor 2x. Then the cap of the height: width and height scale down together. */
function sharp(tag, max = MAX_HEIGHT.adult) {
	const src = get(tag, 'src') ?? '';
	if (/[-@]2x[._]/i.test(src)) {
		tag = tag.replace(/\s(width|height)="(\d+)"/g, (_, name, value) => ` ${name}="${Math.round(Number(value) / 2)}"`);
		if (!/\ssrcset=/.test(tag)) tag = tag.replace(/^<img/, `<img srcset="${src} 2x"`);
	}
	const [w, h] = [Number(get(tag, 'width')), Number(get(tag, 'height'))];
	if (w > 0 && h > max) {
		tag = tag.replace(/\swidth="\d+"/, ` width="${Math.round((w * max) / h)}"`).replace(/\sheight="\d+"/, ` height="${max}"`);
	}
	return tag;
}

/** The hidden mark of a missing screen. A reader sees nothing: a visible "Schermbeeld volgt" read as a promise
 *  that nobody keeps (review A and B of runs 2 and 3, PC-PROMISE). sitecheck.py --release fails on the mark (A10). */
function placeholder(lang, what, open) {
	return `<span class="ds-shot-todo" hidden data-pagefind-ignore data-ds-todo="${attr(open ?? 'screen')}" data-ds-what="${attr(what)}"></span>`;
}

function zoom(tag) {
	return /data-zoom/.test(tag) ? tag : tag.replace(/^<img/, '<img data-zoom="true"');
}

function figure(match, img, max) {
	const title = get(img, 'title');
	const screen = RASTER.test(get(img, 'src') ?? '');
	if (!title && !screen) return match;
	let tag = screen ? sharp(img.replace(/\stitle="[^"]*"/, ''), max) : img.replace(/\stitle="[^"]*"/, '');
	if (screen) tag = zoom(tag);
	const caption = title ? `<figcaption>${title}</figcaption>` : '';
	const tall = screen && Number(get(tag, 'height')) > 1.25 * Number(get(tag, 'width'));  // a whole phone screen
	return `<figure class="ds-figure ${screen ? 'ds-figure--screen' : 'ds-figure--plain'}${tall ? ' ds-figure--tall' : ''}">${tag}${caption}</figure>`;
}

function screenPair(match, light, dark, max) {
	if (!/-dark[._]/i.test(get(dark, 'src') ?? '') || !RASTER.test(get(light, 'src') ?? '')) return match;
	const title = get(light, 'title');
	const one = (tag, kind) => zoom(sharp(tag.replace(/\stitle="[^"]*"/, ''), max)).replace(/^<img/, `<img class="ds-figure__${kind}"`);
	const caption = title ? `<figcaption>${title}</figcaption>` : '';
	return `<figure class="ds-figure ds-figure--screen ds-figure--pair">${one(light, 'light')}${one(dark, 'dark')}${caption}</figure>`;
}

/** An image directly in a list item (a tight list) becomes a figure too. A figure, a picture, and a link keep their image. */
function listImages(body, make) {
	let depth = 0;
	const parts = /<li\b[^>]*>|<\/li>|<figure\b[\s\S]*?<\/figure>|<picture\b[\s\S]*?<\/picture>|<a\b[^>]*>[\s\S]*?<\/a>|<img\b[^>]*>/gi;
	return body.replace(parts, (m) => {
		if (/^<li/i.test(m)) depth += 1;
		else if (/^<\/li/i.test(m)) depth = Math.max(0, depth - 1);
		else if (depth > 0 && /^<img/i.test(m)) return make(m);
		return m;
	});
}

/** The route of a source file of the docs collection: klusjes/index.md gives /klusjes/. */
function route(file) {
	const path = file.replace(/\.(md|mdx)$/, '').replace(/(^|\/)index$/, '');
	return '/' + (path ? path + '/' : '');
}

export function rewrite(html, ctx = {}) {
	const lang = html.match(/<html[^>]*\slang="([^"]*)"/i)?.[1] ?? 'en';
	// No page shows a visible placeholder: a child read "Schermbeeld volgt" as a broken page (review A of
	// run 1), and large public docs sites show a screen only where it helps. The text step stays.
	const child = /data-reader="child"/.test(html);
	html = html.replace(TODO_SHOT, (_, what, open) => placeholder(lang, what.replace(/[<>]/g, ''), open));
	html = html.replace(/<!--[\s\S]*?-->/g, '');
	const max = child ? MAX_HEIGHT.child : MAX_HEIGHT.adult;
	const start = html.indexOf('class="sl-markdown-content');
	if (start < 0) return html;
	const end = html.indexOf('<footer', start);
	let body = html.slice(start, end < 0 ? undefined : end);
	if (ctx.source) {
		body = body.replace(/\shref="(?!\w+:|\/|#)([^"#]+?\.mdx?)(#[^"]*)?"/gi, (m, target, hash = '') => {
			const file = join(dirname(ctx.source), target).replace(/\\/g, '/');
			return file.startsWith('..') ? m : ` href="${ctx.base ?? '/'}${route(file).slice(1)}${hash}"`;
		});
	}
	body = body.replace(/<p>\s*(<img\b[^>]*>)\s*(<img\b[^>]*>)\s*<\/p>/gi, (m, a, b) => screenPair(m, a, b, max));
	body = body.replace(/<p>\s*(<img\b[^>]*>)\s*<\/p>/gi, (m, img) => (ctx.diagram?.(img) ?? figure(m, img, max)));
	body = listImages(body, (img) => ctx.diagram?.(img) ?? figure(img, img, max));
	body = body.replace(/<table\b[\s\S]*?<\/table>/gi, (m) => (/ds-table/.test(m) ? m : table(m)));
	body = body.replace(/<img\b[^>]*>/i, (img) => img.replace(/\sloading="lazy"/, ' loading="eager"'));
	return html.slice(0, start) + body + (end < 0 ? '' : html.slice(end));
}

// A site under a sub-path (astro.config.mjs base '/repo/'): a root-absolute link of a component (a route of nav.json)
// goes under that path too, so the site works on the host (check A43). Astro gives its own links the base already.
export function rebase(html, base = '/') {
	if (base === '/') return html;
	const fix = (url) => (url.startsWith('/') && !url.startsWith('//') && !url.startsWith(base) ? base + url.slice(1) : url);
	return html
		.replace(/(\s(?:href|src|action|poster)=")([^"]*)"/gi, (m, a, url) => a + fix(url) + '"')
		.replace(/(\ssrcset=")([^"]*)"/gi, (m, a, set) => a + set.split(',').map((s) => s.replace(/^(\s*)(\S+)/, (x, sp, u) => sp + fix(u))).join(',') + '"');
}

async function files(dir, ext = '.html', skip = ['_astro', 'pagefind', 'scalar']) {
	const out = [];
	if (!existsSync(dir)) return out;
	for (const entry of await readdir(dir, { withFileTypes: true })) {
		const path = join(dir, entry.name);
		if (entry.isDirectory() && !skip.includes(entry.name)) out.push(...await files(path, ext, skip));
		else if (entry.name.endsWith(ext)) out.push(path);
	}
	return out;
}

/** The text font of a design variant (src/styles/variant/variant.css), for the diagrams: an SVG in an img loads no
 * font of the page, so the build puts the latin file of the font into each diagram file as a data URL. */
async function variantFont(srcDir) {
	const css = join(srcDir, 'styles', 'variant', 'variant.css');
	if (!existsSync(css)) return null;
	const face = [...(await readFile(css, 'utf8')).matchAll(/@font-face\s*{[^}]*}/g)].map((m) => m[0])
		.find((f) => !/Mono|Fallback/.test(f) && /url\('fonts\/[^']*latin-wght[^']*'\)/.test(f) && /U\+0000/.test(f));
	const file = face?.match(/url\('(fonts\/[^']+)'\)/)?.[1];
	return file ? (await readFile(join(srcDir, 'styles', 'variant', file))).toString('base64') : null;
}

/** Put the font of the variant into each diagram file of the build, so its text uses the font of the site. */
async function embedFont(dist, font) {
	for (const file of await files(dist, '.svg', [])) {
		if (!/-(narrow|wide)-(light|dark)\b/.test(basename(file))) continue;
		const svg = await readFile(file, 'utf8');
		if (svg.includes('DS Diagram') || !/font-family="/.test(svg)) continue;
		const style = `<style>@font-face{font-family:'DS Diagram';font-weight:100 900;src:url(data:font/woff2;base64,${font}) format('woff2')}</style>`;
		await writeFile(file, svg.replace(/font-family="/g, `font-family="'DS Diagram', `).replace(/(<svg\b[^>]*>)/, `$1${style}`));
	}
}

/** The diagram pair of a Markdown image <name>-narrow-light.svg or <name>-wide-light.svg. */
function diagrams(svgs, dist, base, copies) {
	return (img) => {
		const src = get(img, 'src') ?? '';
		const m = basename(src).match(/^(.+)-(narrow|wide)-light(?:\.[\w-]+)?\.svg$/);
		if (!m) return undefined;
		const [, name, size] = m;
		const files = Object.fromEntries(['narrow-light', 'narrow-dark', 'wide-light', 'wide-dark']
			.map((k) => [k, svgs.get(`${name}-${k}.svg`)]).filter(([, f]) => f));
		const small = size === 'narrow' ? 'narrow' : 'wide';
		if (!files[`${small}-dark`]) return undefined;
		const url = (key) => {
			copies.set(files[key], join(dist, '_astro', 'ds', basename(files[key])));
			return `${base}_astro/ds/${basename(files[key])}`;
		};
		const alt = get(img, 'alt') ?? '';
		const title = get(img, 'title');
		// The natural width of the SVG: the image shrinks to 86 % of it at most, then its frame scrolls (B3).
		const natural = Number(readFileSync(files[`${small}-light`] ?? files[`${small}-dark`], 'utf8').match(/<svg\b[^>]*\swidth="([\d.]+)/)?.[1]) || 0;
		const style = natural ? ` style="--ds-natural: ${natural}px"` : '';
		const pic = (theme) => {
			const wide = small === 'narrow' && files[`wide-${theme}`] ? `<source media="(min-width: 64rem) and (max-width: 71.99rem), (min-width: 80rem)" srcset="${url(`wide-${theme}`)}">` : '';
			const tag = (theme === 'light' ? img.replace(/\stitle="[^"]*"/, '') : img.replace(/\ssrc="[^"]*"/, ` src="${url(`${small}-dark`)}"`).replace(/\stitle="[^"]*"/, '')).replace(/^<img\b/, `<img${style}`);
			return `<picture class="ds-figure__${theme}">${wide}${tag}</picture>`;
		};
		const caption = title ? `<figcaption>${title}</figcaption>` : '';
		return `<figure class="ds-figure ds-figure--pair ds-figure--diagram" data-scroll-figure data-alt="${attr(alt)}">${pic('light')}${pic('dark')}${caption}</figure>`;
	};
}

export default function docsHtml() {
	let srcDir = '';
	let base = '/';
	return {
		name: 'docs-html',
		hooks: {
			'astro:config:done': ({ config }) => {
				srcDir = fileURLToPath(config.srcDir);
				base = config.base.endsWith('/') ? config.base : config.base + '/';
			},
			'astro:build:done': async ({ dir }) => {
				const dist = fileURLToPath(dir);
				const content = join(srcDir, 'content', 'docs');
				const sources = new Map();
				for (const f of [...await files(content, '.md', []), ...await files(content, '.mdx', [])]) {
					sources.set(route(relative(content, f).replace(/\\/g, '/')), relative(content, f).replace(/\\/g, '/'));
				}
				const svgs = new Map((await files(content, '.svg', [])).map((f) => [basename(f), f]));
				const copies = new Map();
				const diagram = diagrams(svgs, dist, base, copies);
				for (const file of await files(dist)) {
					const at = '/' + relative(dist, dirname(file)).replace(/\\/g, '/');
					const page = at.endsWith('/') ? at : at + '/';
					const html = await readFile(file, 'utf8');
					// Site fix of run 2b: a fallback page /<lang>/x/ has no source of its own. Its links resolve from the
					// source page x, under /<lang>/, so they stay in the language of the reader.
					const key = (page.startsWith(base) ? page.slice(base.length - 1) : page) || '/';  // dist has no base folder
					const fb = !sources.has(key) && key.match(/^\/([a-z]{2,3}(?:-[A-Z]{2})?)\/(.*)$/);
					const source = sources.get(key) ?? (fb ? sources.get('/' + fb[2]) : undefined);
					const next = rebase(rewrite(html, { source, base: fb && source ? base + fb[1] + '/' : base, diagram }), base);
					if (next !== html) await writeFile(file, next);
				}
				for (const [from, to] of copies) {
					await mkdir(dirname(to), { recursive: true });
					await copyFile(from, to);
				}
				const font = await variantFont(srcDir);
				if (font) await embedFont(dist, font);
			},
		},
	};
}
