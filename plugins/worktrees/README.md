<div align="center">

# worktrees

**Which of these worktrees can I delete?**

Every git worktree of the repo in one pane: a dot for how stale it is, its size and a bar of where your disk goes, who's using it, and a button to remove it.

[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757?style=flat-square)](#install)
[![macOS | Linux](https://img.shields.io/badge/platform-macOS%20%7C%20Linux-555?style=flat-square)](#requirements)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f?style=flat-square)](../../LICENSE)
[![Website](https://img.shields.io/badge/website-qolmods.dev%2Fworktrees-D97757?style=flat-square)](https://qolmods.dev/worktrees/)

</div>

<img src="assets/preview-desktop.svg" alt="The Claude desktop app. On the left Claude is at work in a worktree, running the tests. Docked on the right, the worktrees pane for my-app: 13.5 GB in a bar split by worktree and colored by staleness, and 7 worktrees, 2 stale, 7.1 GB to reclaim. Then each worktree with a dot, its size and a Remove button: main, the main worktree, 1.8 GB; old-experiment, folder missing; spike/graphql, very stale, 3 months ago, 12 changes, 4.2 GB; feature/rate-limit, stale, 3 weeks ago, 2.9 GB, opened to show its path, its last commit and Claude session, and that it is clean with its remote branch deleted; fix/flaky-cart-test, idle, 940 MB; checkout-redesign, in use by another Claude session, 2.4 GB; and claude/upload-retries, marked you're here, 1.3 GB. Below: Refresh, By size and Prune 1." width="100%">
<p><sub><code>/worktree</code> in the Claude desktop app</sub></p>

<img src="assets/preview-cli.svg" alt="A Claude Code terminal after /worktree. Above the prompt, the pane: my-app, 13.5 GB, a bar of where the disk goes colored by staleness, and 7 worktrees, 2 stale, 7.1 GB to reclaim. Then a worktree every two lines, with a colored dot, its size, and what matters: main, the main worktree, active 5h ago; old-experiment, folder missing; spike/graphql, very stale, 3mo ago, 12 changes, 3 ahead, 4.2 GB; feature/rate-limit, stale, 3w ago, 2.9 GB; fix/flaky-cart-test, idle, 6d ago; checkout-redesign, in use, 7 changes; claude/upload-retries, you're here, 4 changes. Remove is at the end of each line that can go, and r: Refresh, s: By size and p: Prune 1 are under the list.">
<p><sub><code>/worktree</code> in the terminal</sub></p>

<img src="assets/preview-remove.svg" alt="Remove, asked once more, for two worktrees. feature/rate-limit, stale, 3 weeks ago, 2.9 GB: Remove feature/rate-limit? Deletes the folder, frees 2.9 GB, the branch stays; buttons Remove and Cancel. checkout-redesign, in use, 2.4 GB: Remove checkout-redesign? Deletes the folder, frees 2.4 GB, the branch stays; two warnings, 7 uncommitted changes will be lost and a Claude session is working in it; buttons Discard & remove and Cancel." width="100%">
<p><sub>Remove asks once more, and says what goes</sub></p>

## Features

- 🌳 **Every worktree, one pane.** Type `/worktree` and every worktree of the session's repo is listed: the main one, Claude's own under `.claude/worktrees/`, and any you made elsewhere.
- 🕰️ **How stale each is.** Active, Idle, Stale or Very stale, from the newest of its last commit, its last edit to an uncommitted file and the last Claude session that ran there. You set the number of days (14 by default).
- 💾 **What it takes on disk.** Each folder measured with `du`, the main one without the worktrees nested in it, plus a total and how much of it is in stale ones. Sort by stalest or largest.
- ◉ **Who is using it.** A callout on the worktree this session runs in, and on any other worktree a Claude Code session is running in right now.
- 🧹 **Remove, safely.** Remove asks once more and says what goes: the folder and the space it frees, any uncommitted changes, and whether a Claude session would lose its folder. It runs `git worktree remove`, so the branch and its commits stay. The main worktree and this session's can't be removed. Folders deleted by hand are pruned from git's list with one press.
- 🧭 **What it holds.** Clean or how many uncommitted changes, commits not yet in `origin/main`, commits not pushed, and whether the remote branch was deleted (merged, usually).
- 🔒 **Local only.** It runs `git`, `du` and `lsof` on your machine and sends nothing anywhere. Nothing changes until you press Remove twice.

## Install

Type this at the prompt of a Claude Code terminal session:

```
/plugin install worktrees --marketplace aseem-upadhyay/qol-mods
```

Answer `y` to add the marketplace (only the first time), then pick the **user** scope so the mod loads in every session. Installing from a terminal also makes the mod load in the desktop app's Code tab.

## Use

```
/worktree
```

opens the pane. Press a worktree's name for its details: path, last commit, edit and Claude session, and what it holds. **Refresh** (`r`) reads everything again and measures every folder anew; **By size** / **By staleness** (`s`) changes the order; **Prune** (`p`) appears when git lists a worktree whose folder is gone. Where no pane can be drawn, `/worktree` answers with the same list as text.

## Settings

| Setting | Default | What it does |
| --- | --- | --- |
| Stale after (days) | 14 | No commit, edit or Claude session for this long marks a worktree stale; four times this marks it very stale |

## Requirements

- `git`.
- `lsof`, to see which worktrees a Claude session is running in (macOS has it; on Linux install it if it's missing). Without it everything else still works.

## How it works

- **Staleness** is the newest of: HEAD's commit time, the newest change to a file with uncommitted changes, and the newest write to a transcript in `~/.claude/projects` for a session started in that folder. Reading `git status` is done without optional locks, so looking never touches a worktree's index.
- **Live sessions** are the `claude` processes whose working directory is inside the worktree (`lsof -d cwd`), checked again when you press Remove.
- **Sizes** are `du -sk`, three at a time, shown as they come in.
- **Remove** is `git worktree remove <path>`, with `--force` only when you confirm discarding uncommitted changes. Ignored files in the folder (build output, `node_modules`, `.env`) are deleted with it.

The images in `assets/` are drawn by `scripts/worktrees-assets.py` from a made-up repo, through the pane's own drawing code; it needs [bun](https://bun.sh) to run it.
