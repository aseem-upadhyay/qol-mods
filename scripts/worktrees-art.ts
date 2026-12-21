/**
 * What worktrees draws for the README's pictures, as JSON on stdout, for
 * scripts/worktrees-assets.py to set in its images.
 *
 * Run by that script: bun scripts/worktrees-art.ts
 *
 * The repo is made up: my-app, with six worktrees and one whose folder was
 * deleted by hand. Every picture is the pane's own `drawPane` on it. A small
 * element table records the trees it returns, as plain boxes, text and
 * buttons with their props; the script lays them out, on the character grid
 * for the terminal and in the app's font for the desktop.
 */
import { sorted } from '../plugins/worktrees/hooks/facts'
import { drawPane } from '../plugins/worktrees/hooks/pane'
import type { PaneActions, PaneContext } from '../plugins/worktrees/hooks/pane'
import type { Scan, Sizes, Worktree } from '../plugins/worktrees/types'

// ---------------------------------------------------------------- elements

type Props = Record<string, unknown>
type Node = { tag: string; props: Props; kids: (Node | string)[] }

const flat = (kids: unknown[]): (Node | string)[] =>
  kids.flatMap(k => (Array.isArray(k) ? flat(k) : k === null || k === undefined || k === false || k === true ? [] : [typeof k === 'object' ? (k as Node) : String(k)]))

// JSX in the plugin's modules compiles to the global `h`.
;(globalThis as unknown as { h: unknown }).h = (tag: unknown, props: Props | null, ...kids: unknown[]) =>
  typeof tag === 'function' ? (tag as (p: Props) => Node)({ ...(props ?? {}), children: kids }) : { tag: String(tag), props: props ?? {}, kids: flat(kids) }
;(globalThis as unknown as { Fragment: string }).Fragment = 'Box'

const element = (tag: string) => (props: Props) => ({ tag, props, kids: flat([props.children]) })
const E = Object.fromEntries(['Box', 'Text', 'Button'].map(t => [t, element(t)]))

/** What a tree's props keep in the JSON: plain values, so no closures and no children. */
function plain(props: Props): Props {
  return Object.fromEntries(Object.entries(props).filter(([k, v]) => k !== 'children' && typeof v !== 'function' && v !== undefined))
}

/**
 * Bun compiles the plugin's JSX through its own React-style runtime rather than
 * the global `h`: elements arrive as `{ type, props: { children } }`, `type`
 * the element table's constructor. This turns them into the nodes above.
 */
function normalize(v: unknown): (Node | string)[] {
  if (v === null || v === undefined || v === false || v === true) return []
  if (Array.isArray(v)) return v.flatMap(normalize)
  if (typeof v !== 'object') return [String(v)]
  const el = v as { type?: unknown; props?: Props; tag?: string; kids?: unknown[]; key?: unknown }
  if (el.tag !== undefined) return [{ tag: el.tag, props: plain(el.props ?? {}), kids: (el.kids ?? []).flatMap(normalize) }]
  if (typeof el.type === 'function') {
    const made = (el.type as (p: Props) => Node)(el.props ?? {})
    return [{ tag: made.tag, props: plain(made.props), kids: normalize((el.props ?? {}).children) }]
  }
  if (typeof el.type === 'string') return [{ tag: el.type, props: plain(el.props ?? {}), kids: normalize((el.props ?? {}).children) }]
  return []
}

// ---------------------------------------------------------------- the made-up repo

/** Saturday 12 December 2026, 15:20 UTC. */
const NOW = Date.UTC(2026, 11, 12, 15, 20)
const MIN = 60 * 1000
const HOUR = 60 * MIN
const DAY = 24 * HOUR
const GB = 1024 * 1024

const HOME = '/Users/you'
const ROOT = `${HOME}/code/my-app`
const UPLOAD = `${ROOT}/.claude/worktrees/upload-retries`
const CHECKOUT = `${ROOT}/.claude/worktrees/checkout-redesign`
const CART = `${ROOT}/.claude/worktrees/flaky-cart-test`
const RATE = `${ROOT}/.claude/worktrees/rate-limit`
const GRAPHQL = `${HOME}/code/my-app-graphql`
const GONE = `${ROOT}/.claude/worktrees/old-experiment`

function worktree(path: string, branch: string, o: Partial<Worktree>): Worktree {
  return {
    path,
    branch,
    head: 'a1b2c3d4e5f6',
    isMain: false,
    isLocked: false,
    lockReason: null,
    isMissing: false,
    lastCommitAt: null,
    lastEditAt: null,
    lastSessionAt: null,
    dirty: 0,
    ahead: 0,
    unpushed: 0,
    isUpstreamGone: false,
    liveSessions: 0,
    isThisSession: false,
    ...o,
  }
}

const WORKTREES: Worktree[] = [
  worktree(ROOT, 'main', { isMain: true, lastCommitAt: NOW - 5 * HOUR, lastSessionAt: NOW - 2 * DAY }),
  // This session: Claude is adding retries to the upload client in it.
  worktree(UPLOAD, 'claude/upload-retries', {
    lastCommitAt: NOW - 50 * MIN,
    lastEditAt: NOW - 4 * MIN,
    lastSessionAt: NOW - 20 * 1000,
    dirty: 4,
    ahead: 2,
    unpushed: 2,
    liveSessions: 1,
    isThisSession: true,
  }),
  // Another Claude session is at work here.
  worktree(CHECKOUT, 'checkout-redesign', {
    lastCommitAt: NOW - 1 * DAY,
    lastEditAt: NOW - 3 * HOUR,
    lastSessionAt: NOW - 2 * HOUR,
    dirty: 7,
    ahead: 5,
    unpushed: 1,
    liveSessions: 1,
  }),
  worktree(CART, 'fix/flaky-cart-test', { lastCommitAt: NOW - 6 * DAY, lastSessionAt: NOW - 6 * DAY, ahead: 1 }),
  // Merged on GitHub three weeks ago and its remote branch deleted.
  worktree(RATE, 'feature/rate-limit', {
    lastCommitAt: NOW - 24 * DAY,
    lastSessionAt: NOW - 23 * DAY,
    unpushed: null,
    isUpstreamGone: true,
  }),
  // An experiment nobody went back to, made by hand beside the repo.
  worktree(GRAPHQL, 'spike/graphql', {
    lastCommitAt: NOW - 101 * DAY,
    lastEditAt: NOW - 97 * DAY,
    lastSessionAt: NOW - 99 * DAY,
    dirty: 12,
    ahead: 3,
    unpushed: null,
  }),
  worktree(GONE, 'old-experiment', { isMissing: true, liveSessions: null }),
]

const OWN: Record<string, number> = {
  [UPLOAD]: Math.round(1.3 * GB),
  [CHECKOUT]: Math.round(2.4 * GB),
  [CART]: 940 * 1024,
  [RATE]: Math.round(2.9 * GB),
  [GRAPHQL]: Math.round(4.2 * GB),
}
// du counts the main folder with the four worktrees nested in it.
const NESTED = [UPLOAD, CHECKOUT, CART, RATE].reduce((sum, p) => sum + (OWN[p] ?? 0), 0)
const SIZES: Sizes = { ...OWN, [ROOT]: Math.round(1.8 * GB) + NESTED }

const SCAN: Scan = { status: 'idle', error: null, root: ROOT, base: 'origin/main', worktrees: WORKTREES }

const ACTIONS: PaneActions = { refresh() {}, setSort() {}, prune() {}, toggle() {}, ask() {}, remove() {} }

function pane(o: Partial<PaneContext>): Node {
  const ctx: PaneContext = {
    scan: SCAN,
    sizes: SIZES,
    measuring: [],
    confirm: null,
    busy: null,
    open: null,
    sort: 'stale',
    now: NOW,
    home: HOME,
    staleDays: 14,
    bodyColumns: 60,
    ...o,
  }
  return normalize(drawPane(E as never, ctx, ACTIONS))[0] as Node
}

/** One worktree's card out of a pane: the header is the pane's first child, then a card each, in the pane's order. */
function card(tree: Node, path: string): Node {
  const at = sorted(WORKTREES, 'stale', SIZES).findIndex(w => w.path === path)
  return tree.kids[1 + at] as Node
}

const DESKTOP_COLS = 58
const TERMINAL_COLS = 66

console.log(
  JSON.stringify({
    columns: { desktop: DESKTOP_COLS, terminal: TERMINAL_COLS },
    // The desktop app: the merged branch's details open.
    desktop: pane({ open: RATE, bodyColumns: DESKTOP_COLS }),
    terminal: pane({ bodyColumns: TERMINAL_COLS }),
    // Remove, asked once more: a clean worktree, and one with changes a Claude session is working in.
    questions: [
      card(pane({ confirm: RATE, bodyColumns: DESKTOP_COLS }), RATE),
      card(pane({ confirm: CHECKOUT, bodyColumns: DESKTOP_COLS }), CHECKOUT),
    ],
  }),
)
