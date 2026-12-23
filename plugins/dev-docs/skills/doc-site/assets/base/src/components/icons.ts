// Lucide icons for cards and the title block (@lucide/astro, ISC, pinned in package.json).
// A page names an icon by its key, for example <Card icon="rocket" />.
import ArrowRight from '@lucide/astro/icons/arrow-right';
import BookOpen from '@lucide/astro/icons/book-open';
import Braces from '@lucide/astro/icons/braces';
import Calendar from '@lucide/astro/icons/calendar';
import Check from '@lucide/astro/icons/check';
import CircleQuestionMark from '@lucide/astro/icons/circle-question-mark';
import Clock from '@lucide/astro/icons/clock';
import Code from '@lucide/astro/icons/code';
import Compass from '@lucide/astro/icons/compass';
import Copy from '@lucide/astro/icons/copy';
import FileText from '@lucide/astro/icons/file-text';
import GitBranch from '@lucide/astro/icons/git-branch';
import Heart from '@lucide/astro/icons/heart';
import House from '@lucide/astro/icons/house';
import Kanban from '@lucide/astro/icons/kanban';
import KeyRound from '@lucide/astro/icons/key-round';
import LayoutGrid from '@lucide/astro/icons/layout-grid';
import LifeBuoy from '@lucide/astro/icons/life-buoy';
import ListChecks from '@lucide/astro/icons/list-checks';
import ListTodo from '@lucide/astro/icons/list-todo';
import Package from '@lucide/astro/icons/package';
import Pencil from '@lucide/astro/icons/pencil';
import Plug from '@lucide/astro/icons/plug';
import Rocket from '@lucide/astro/icons/rocket';
import Search from '@lucide/astro/icons/search';
import Settings from '@lucide/astro/icons/settings';
import ShieldCheck from '@lucide/astro/icons/shield-check';
import Sparkles from '@lucide/astro/icons/sparkles';
import SquarePen from '@lucide/astro/icons/square-pen';
import Star from '@lucide/astro/icons/star';
import Terminal from '@lucide/astro/icons/terminal';
import Users from '@lucide/astro/icons/users';
import Webhook from '@lucide/astro/icons/webhook';
import Workflow from '@lucide/astro/icons/workflow';
import Wrench from '@lucide/astro/icons/wrench';

export const icons = {
	'arrow-right': ArrowRight,
	'book-open': BookOpen,
	'braces': Braces,
	'calendar': Calendar,
	'check': Check,
	'circle-question-mark': CircleQuestionMark,
	'clock': Clock,
	'code': Code,
	'compass': Compass,
	'copy': Copy,
	'file-text': FileText,
	'git-branch': GitBranch,
	'heart': Heart,
	'house': House,
	'kanban': Kanban,
	'key-round': KeyRound,
	'layout-grid': LayoutGrid,
	'life-buoy': LifeBuoy,
	'list-checks': ListChecks,
	'list-todo': ListTodo,
	'package': Package,
	'pencil': Pencil,
	'plug': Plug,
	'rocket': Rocket,
	'search': Search,
	'settings': Settings,
	'shield-check': ShieldCheck,
	'sparkles': Sparkles,
	'square-pen': SquarePen,
	'star': Star,
	'terminal': Terminal,
	'users': Users,
	'webhook': Webhook,
	'workflow': Workflow,
	'wrench': Wrench,
} as const;

export type IconName = keyof typeof icons;
