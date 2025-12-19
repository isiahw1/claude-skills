# Claude Code Skills Collection

A collection of custom skills for [Claude Code](https://github.com/anthropics/claude-code), Anthropic's agentic coding assistant.

## Installation

Copy any skill folder into your Claude Code skills directory:

```bash
# Copy a skill to your local skills directory
cp -r skills/md-tuner ~/.claude/skills/

# Or symlink for easier updates
ln -s $(pwd)/skills/md-tuner ~/.claude/skills/md-tuner
```

## Available Skills

### google-search-console

Query and analyze Google Search Console data for comprehensive SEO insights.

**Use when:** Users want to analyze search performance, find content optimization opportunities, check URL index status, manage sitemaps, or make data-driven content decisions.

**Features:**
- Search Analytics (clicks, impressions, CTR, position)
- URL Inspection (index status, mobile usability, rich results)
- Sitemap management (list, submit, delete, health monitoring)
- Content optimization opportunity detection
- Multi-property support
- Bundled Python scripts for common workflows

**Includes:** 10 Python scripts, 3 reference guides

[View skill →](skills/google-search-console/SKILL.md)

---

### bing-webmaster-tools

Query and analyze Bing Webmaster Tools data for SEO insights. Complements Google Search Console.

**Use when:** Users want to analyze Bing search performance, submit URLs for indexing, manage sitemaps, analyze backlinks, or get crawl statistics.

**Features:**
- Traffic analysis (clicks, impressions, CTR, position)
- URL submission for immediate indexing (Bing-exclusive)
- Backlink analysis (Bing-exclusive)
- Crawl statistics and error monitoring
- Sitemap management
- Bundled Python scripts for common workflows

**Includes:** 11 Python scripts, 3 reference guides

[View skill →](skills/bing-webmaster-tools/SKILL.md)

---

### md-tuner

Analyze and optimize `CLAUDE.md` or `AGENTS.md` files for maximum effectiveness.

**Use when:** Users ask to review, improve, optimize, or audit their Claude configuration files.

**Features:**
- Line count analysis (target: under 300 lines)
- Instruction density scoring
- Progressive disclosure recommendations
- Best practices adherence checks
- Weighted scoring system

[View skill →](skills/md-tuner/SKILL.md)

## Skill Format

Skills follow the Claude Code skill format with YAML frontmatter:

```markdown
---
name: skill-name
description: When to use this skill and what it does
---

# Skill Title

Skill content with instructions, checklists, and workflows.
```

## Contributing

1. Create a new folder under `skills/` with your skill name
2. Add a `SKILL.md` file with proper frontmatter
3. Test the skill in Claude Code
4. Submit a PR with a description of the skill's purpose

## Resources

- [Claude Code Documentation](https://docs.anthropic.com/en/docs/claude-code)
- [Skills Documentation](https://docs.anthropic.com/en/docs/claude-code/skills)
- [Anthropic's Skills Repository](https://github.com/anthropics/claude-code/tree/main/.claude/skills)

## License

Apache License 2.0 - See [LICENSE](LICENSE)
