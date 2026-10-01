# Quick Usage Guide

## Problem

Your GitHub wiki has broken internal links. This validation system helps you find and fix them before committing.

## Quick Start

### 1. Check for broken links

```bash
cd /path/to/wiki
python3 scripts/validate-wiki-links.py
```

This will show all broken links in your markdown files.

### 2. Understanding the errors

**Common issue**: Links include directory prefixes that shouldn't be there.

```markdown
# ❌ Wrong (includes directory in link name)
[Some Page](Directory-Some-Page)
[Some Page](Directory/Some-Page)

# ✅ Correct (just the file name)
[Some Page](Some-Page)
```

**Why?** GitHub wiki links use the **file name only**, not the directory path.

### 3. Fix the links

**Option A: Auto-fix (recommended for bulk changes)**
```bash
# Preview what will change
python3 scripts/fix-wiki-links.py --dry-run

# Apply the fixes
python3 scripts/fix-wiki-links.py
```

**Option B: Manual fix**
Edit the markdown files based on the validator output.

### 4. Verify fixes

```bash
python3 scripts/validate-wiki-links.py
```

Should show: `✅ All wiki links are valid!`

### 5. Commit

```bash
git add .
git commit -m "Fix wiki links"
```

The pre-commit hook will automatically validate before allowing the commit.

## GitHub Wiki Link Rules

### Rule 1: Use file name only (no directory path)

Your wiki has this structure:
```
wiki/
├── API/
│   ├── API-Commands.md
│   └── API-Overview.md
├── Getting-Started/
│   └── Quick-Start.md
└── Use-Cases/
    └── DDoS-Mitigation.md
```

Link to these files like this:
```markdown
[API Commands](API-Commands)           # ✅ Just the filename
[Quick Start](Quick-Start)             # ✅ Just the filename
[DDoS Mitigation](DDoS-Mitigation)     # ✅ Just the filename
```

NOT like this (`Some-Page` stands for a real page):
```markdown
[Some Page](Directory/Some-Page)       # ❌ No paths
[Some Page](Directory-Some-Page)       # ❌ No directory prefix
```

These examples use a made-up page name because `fix-wiki-links.py` also rewrites links inside code blocks, so a wrong link to a real page here would be "fixed" too.

### Rule 2: No .md extension

```markdown
[API Overview](API-Overview)       # ✅ No extension
[API Overview](API-Overview.md)    # ❌ Don't include .md
```

### Rule 3: Anchors are lowercase with hyphens

```markdown
# Header: "API Overview"
[Link](#api-overview)              # ✅ Lowercase, spaces → hyphens

# Header: "Getting Started (v5)"
[Link](#getting-started-v5)        # ✅ Parentheses removed
```

## Pre-Commit Hook

The pre-commit hook runs automatically when you `git commit`.

**If it blocks your commit:**
1. Read the error message to see which links are broken
2. Fix those links
3. Try committing again

**To bypass** (not recommended):
```bash
git commit --no-verify
```

## Troubleshooting

### "target not found" errors

**Problem**: ``[Text](Page-Name)`` but `Page-Name.md` doesn't exist.

**Solutions**:
1. Check actual file name: `find . -name "*Page*"`
2. Remove directory prefixes from link
3. Check for typos

### "anchor not found" warnings

**Problem**: ``[Text](Page#section)`` but Page.md doesn't have that header.

**Solutions**:
1. Check exact header text in target file
2. Remember GitHub converts to lowercase and replaces spaces
3. This is a WARNING, not an ERROR (won't block commits)

### Pre-commit hook not working

**Problem**: Hook doesn't run on commit.

**Solutions**:
```bash
# Make hook executable
chmod +x .git/hooks/pre-commit

# Verify it exists
ls -la .git/hooks/pre-commit

# Test manually
.git/hooks/pre-commit
```

## Examples

### Before (broken links)

```markdown
_Sidebar.md:
- [Some Page](Directory-Some-Page)               # ❌ Wrong
- [Other Page](Directory/Sub-Directory/Other-Page) # ❌ Wrong
```

### After (fixed links)

```markdown
_Sidebar.md:
- [Some Page](Some-Page)                         # ✅ Correct
- [Other Page](Other-Page)                       # ✅ Correct
```

## Need Help?

1. Run validator to see all errors: `python3 scripts/validate-wiki-links.py`
2. Check `scripts/README.md` for detailed documentation
3. File an issue on GitHub

---

**Remember**: GitHub wikis are flat - they don't use directory paths in links, only file names!
