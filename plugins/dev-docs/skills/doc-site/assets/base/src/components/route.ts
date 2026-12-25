// Helpers for components that also render outside a Starlight page (for example llms.txt).
type Locals = { starlightRoute?: { lang: string }; t?: (key: string) => string };

export function pageLang(locals: Locals, fallback = 'en'): string {
	try {
		return locals.starlightRoute?.lang ?? fallback;
	} catch {
		return fallback;
	}
}

export function text(locals: Locals, key: string, fallback: string): string {
	try {
		return locals.t?.(key) ?? fallback;
	} catch {
		return fallback;
	}
}
