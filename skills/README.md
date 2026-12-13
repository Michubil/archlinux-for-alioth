# Linux kernel skills

The skill files and Coccinelle reference are verbatim from Sasha Levin's Linux `agents` branch at `d8d07dd58c628bdf2424179d7acc01f393723821`. [Source](https://git.kernel.org/pub/scm/linux/kernel/git/sashal/linux.git/tree/agents/skills?id=d8d07dd58c628bdf2424179d7acc01f393723821) · [GPL-2.0-only](COPYING)

- [commit-message](commit-message/SKILL.md) for patch and cover-letter wording.
- [find-fixes](find-fixes/SKILL.md) for regression attribution and `Fixes:` tags.
- [stable-tag](stable-tag/SKILL.md) for stable backport eligibility and prerequisites.
- [find-siblings](find-siblings/SKILL.md) for related instances of a confirmed defect.

Codex discovers the skills through [`.agents/skills/`](../.agents/skills/). The [project checker](../scripts/check-project) verifies the relative links and skill names. Record the source revision above when syncing upstream.

Resolve kernel paths in `sources/linux/` and follow [AGENTS.md](../AGENTS.md). Verify official refs when the shallow checkout lacks the required history. [Optional Coccinelle search](find-siblings/references/coccinelle.md)
