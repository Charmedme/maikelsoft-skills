// Expressive Code: the code theme of the site, made from the tokens (design.md, section 3).
// The theme files are written by scaffold.py. Do not use a stock theme.
import { defineEcConfig, ExpressiveCodeTheme } from '@astrojs/starlight/expressive-code';
import dark from './src/styles/code-dark.json' with { type: 'json' };
import light from './src/styles/code-light.json' with { type: 'json' };
import site from './src/site.json' with { type: 'json' };

// The ground of each code theme, as scaffold.py wrote it from the tokens.
const grounds = { dark: dark.colors['editor.background'], light: light.colors['editor.background'] };

export default defineEcConfig({
	themes: [new ExpressiveCodeTheme(dark), new ExpressiveCodeTheme(light)],
	useStarlightUiThemeColors: true,
	// Starlight puts a fixed grey under each code theme. A design variant has its own ground for a code block,
	// also a dark one in the light theme. Then the contrast of the syntax colours must count on that ground.
	customizeTheme: (theme) => {
		if (site.variant) theme.bg = theme.colors['editor.background'] = grounds[theme.type];
		return theme;
	},
	// A shell block looks like each other code block: no window dots, a title or the language.
	// Code scrolls in its own box (design.md, section 5). Footer.astro makes each box focusable.
	defaultProps: { frame: 'code' },
	minSyntaxHighlightingColorContrast: 4.5,
	styleOverrides: {
		borderRadius: '8px',
		borderColor: 'var(--ds-border)',
		codeLineHeight: '1.6',
		codePaddingBlock: '0.875rem',
		codePaddingInline: '1.125rem',
		frames: {
			editorTabBarBackground: 'var(--ds-sunken)',
			editorActiveTabBackground: 'var(--ds-sunken)',
			editorActiveTabForeground: 'var(--ds-muted)',
			editorActiveTabIndicatorTopColor: 'transparent',
			editorActiveTabIndicatorBottomColor: 'transparent',
			editorActiveTabIndicatorHeight: '0px',
			editorTabBorderRadius: '0px',
			editorTabBarBorderBottomColor: 'var(--ds-border)',
			terminalTitlebarBackground: 'var(--ds-sunken)',
			terminalTitlebarBorderBottomColor: 'var(--ds-border)',
			inlineButtonBorder: 'var(--ds-border-strong)',
			tooltipSuccessBackground: 'var(--ds-tip)',
		},
	},
});
