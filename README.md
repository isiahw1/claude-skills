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
