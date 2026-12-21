// Content collections. The docs schema requires the front-matter fields of page-types.md,
// so that the build fails when a page misses one. The i18n schema adds the strings of the
// site components (keys ds.*).
import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader, i18nLoader } from '@astrojs/starlight/loaders';
import { docsSchema, i18nSchema } from '@astrojs/starlight/schema';

const TYPES = [
	'start', 'tutorial', 'quickstart', 'how-to', 'process', 'explanation', 'reference', 'glossary',
	'troubleshooting', 'whats-new', 'changelog', 'api-reference', 'about', 'faq',
] as const;

const fields = z.object({
	description: z.string().min(1),
	type: z.enum(TYPES),
	owner: z.string().min(1),
	last_validated: z.coerce.date(),
	audience: z.string().regex(/^(end-user|developer)\b/),
	status: z.enum(['draft', 'ready']),
	applies_to: z.string().optional(),
	samples_tested: z.string().optional(),
	source_commit: z.string().optional(),
	blocked_by: z.string().optional(),
});

const strings = z.object({
	'ds.breadcrumb': z.string(), 'ds.start': z.string(), 'ds.draft': z.string(), 'ds.checked': z.string(),
	'ds.updated': z.string(), 'ds.edit': z.string(), 'ds.copy': z.string(), 'ds.copied': z.string(),
	'ds.owner': z.string(), 'ds.version': z.string(), 'ds.report': z.string(), 'ds.firstCall': z.string(),
	'ds.request': z.string(), 'ds.response': z.string(),
}).partial();

export const collections = {
	docs: defineCollection({ loader: docsLoader(), schema: docsSchema({ extend: fields }) }),
	i18n: defineCollection({ loader: i18nLoader(), schema: i18nSchema({ extend: strings }) }),
};
