// Checks the keys of src/content/i18n/*.json against the i18n schema of the installed
// Starlight version. A wrong Pagefind key fails without an error in Starlight, so this
// check runs before each build (npm run build). Exit code 1 on an unknown key.
import { readFileSync, readdirSync } from 'node:fs';

const schema = readFileSync('node_modules/@astrojs/starlight/dist/schemas/i18n.js', 'utf8');
const known = new Set([...schema.matchAll(/"([a-zA-Z0-9]+\.[a-zA-Z0-9_.]+)": z\./g)].map((m) => m[1]));
const own = readFileSync('src/content.config.ts', 'utf8');
for (const m of own.matchAll(/'(ds\.[a-zA-Z]+)'/g)) known.add(m[1]);
if (![...known].some((key) => key.startsWith('pagefind.'))) {
	console.error('check-i18n: no pagefind keys in the Starlight schema. Check the Starlight version.');
	process.exit(1);
}
let bad = 0;
for (const name of readdirSync('src/content/i18n')) {
	const keys = Object.keys(JSON.parse(readFileSync(`src/content/i18n/${name}`, 'utf8')));
	for (const key of keys.filter((k) => !known.has(k))) {
		console.error(`check-i18n: ${name}: unknown key ${key}`);
		bad += 1;
	}
}
process.exit(bad ? 1 : 0);
