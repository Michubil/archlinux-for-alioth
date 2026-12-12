# Linux kernel skills

The skill files and Coccinelle reference are verbatim from Sasha Levin's Linux `agents` branch at `d8d07dd58c628bdf2424179d7acc01f393723821`. [Source](https://git.kernel.org/pub/scm/linux/kernel/git/sashal/linux.git/tree/agents/skills?id=d8d07dd58c628bdf2424179d7acc01f393723821) · [GPL-2.0-only](COPYING)

- [commit-message](commit-message/SKILL.md) for patch and cover-letter wording.
- [find-fixes](find-fixes/SKILL.md) for regression attribution and `Fixes:` tags.
- [stable-tag](stable-tag/SKILL.md) for stable backport eligibility and prerequisites.
- [find-siblings](find-siblings/SKILL.md) for related instances of a confirmed defect.

Codex discovers these skills through relative directory symlinks in [`.agents/skills/`](../.agents/skills/). Each `.agents/skills/<name>` points to `../../skills/<name>`. Update the upstream files here when syncing revisions, record the new source revision above and keep the link names aligned with each `SKILL.md` name.

Resolve kernel paths in `sources/linux/` and follow [AGENTS.md](../AGENTS.md). Verify official refs when the shallow checkout lacks the required history. [Optional Coccinelle search](find-siblings/references/coccinelle.md)
