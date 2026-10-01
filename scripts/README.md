# ExaBGP Wiki Validation Scripts

This directory contains scripts to validate and fix internal links in the ExaBGP wiki markdown files.

## Overview

The validation system ensures that all internal wiki links point to existing files and valid anchors, preventing broken links from being committed to the repository.

## Scripts

### 1. `validate-wiki-links.py`

Validates all internal wiki links in markdown files.

**Features:**
- ✅ Checks wiki-style links: ``[[Page-Name]]``, ``[[Page-Name#anchor]]``, ``[[Text|Page-Name]]``
- ✅ Checks markdown links: ``[text](Page-Name)``, ``[text](Page-Name#anchor)``
- ✅ Validates that target files exist
- ✅ Validates that anchors exist in target files (a missing anchor is a warning, not an error)
- ✅ Skips external links (http, https, mailto, ftp) and same-page `#anchor` links
- ✅ Skips links inside code blocks and inline code
- ✅ Generates detailed error and warning reports

A link with a directory path, such as `API/API-Overview`, is resolved against the file system and is not reported, even though GitHub does not follow it. A link with the directory folded into the name, such as `API-API-Overview`, is reported.

**Usage:**
```bash
# Validate current directory
python3 scripts/validate-wiki-links.py

# Validate specific directory
python3 scripts/validate-wiki-links.py /path/to/wiki

# Exit code 0 if all valid, 1 if errors found
```

**Example output:**
```
Validating 72 markdown files in /Users/thomas/wiki

❌ ERRORS FOUND:

  API/API-Commands.md:
    • Broken markdown link: [Text API](API-Text-API) - target 'API-Text-API' not found

⚠️  WARNINGS:

  Reference/BGP-State-Machine.md:
    • Markdown link [RFC 4271](RFC-Information#rfc-4271) - anchor '#rfc-4271' not found in RFC-Information.md

────────────────────────────────────────────────────────────
Files with errors: 1
Files with warnings: 1
Total errors: 1
Total warnings: 1
```

### 2. `fix-wiki-links.py`

Automatically fixes common wiki link format issues.

**What it fixes:**
- Removes directory prefixes from markdown links (GitHub wiki doesn't use paths)
- Converts `[Text](Directory-Page-Name)` to `[Text](Page-Name)`
- Converts `[Text](Directory/Page-Name)` to `[Text](Page-Name)`
- Keeps the anchor: `[Text](Directory/Page-Name#anchor)` becomes `[Text](Page-Name#anchor)`

It only rewrites a link when `Page-Name.md` exists somewhere in the wiki, and it leaves `[[wiki-style]]` links alone. It does not skip code blocks: a wrong link to a real page in any `.md` file, these docs included, is rewritten too, so use made-up page names in examples.

**Usage:**
```bash
# Dry run (show what would be changed)
python3 scripts/fix-wiki-links.py --dry-run

# Apply fixes
python3 scripts/fix-wiki-links.py

# Fix specific directory
python3 scripts/fix-wiki-links.py /path/to/wiki
```

**Example output:**
```
Fixing links in 72 markdown files...

  ✏️  API/API-Commands.md
  ✏️  API/API-Overview.md
  ✏️  _Sidebar.md

────────────────────────────────────────────────────────────
Files changed: 3
Markdown links fixed: 47
```

## Git Pre-Commit Hook

A pre-commit hook is installed at `.git/hooks/pre-commit` that automatically validates wiki links before allowing commits. Git does not clone hooks, so a fresh checkout does not have it until you copy it there.

**How it works:**
1. When you run `git commit`, the hook runs automatically
2. If any markdown file is staged, it validates the whole wiki, not only the staged files
3. If broken links are found, the commit is blocked (anchor warnings do not block it)
4. Fix the links and try committing again

**Bypassing the hook (not recommended):**
```bash
git commit --no-verify
```

**Manually triggering validation:**
```bash
# Run the validator directly
python3 scripts/validate-wiki-links.py

# Or trigger the hook manually
.git/hooks/pre-commit
```

## GitHub Wiki Link Format

GitHub wikis use a specific link format that differs from regular markdown:

### Correct formats:

**Wiki-style links (recommended):**
```markdown
`[[Page-Name]]`                    # Links to Page-Name.md
`[[Page-Name#anchor]]`              # Links to anchor in Page-Name.md
``[[Custom Text|Page-Name]]``         # Links with custom text
```

**Markdown links:**
```markdown
`[Text](Page-Name)`                 # Links to Page-Name.md
`[Text](Page-Name#anchor)`          # Links to anchor
```

### Common mistakes:

```markdown
❌ [Text](Directory-Page-Name)   # Don't include directory prefix
✅ [Text](Page-Name)             # Use page name only

❌ [Text](Directory/Page-Name)   # Don't use path separators
✅ [Text](Page-Name)             # Use page name only

❌ [Text](Page-Name.md)          # Don't include .md extension
✅ [Text](Page-Name)             # Extension is implicit
```

The validator does not report the last two: it finds the file either way.

## How Validation Works

### Link Resolution

1. **Page name extraction**: Extracts page names from links
2. **File lookup**: Searches for matching `.md` files in the wiki
3. **Relative path support**: Handles both absolute and relative links
4. **Anchor validation**: Extracts headers from target files and validates anchors

### Anchor Generation

GitHub converts markdown headers to anchors using this algorithm:
```
# Original Header      →  Anchor
"API Overview"         →  #api-overview
"IPv4/IPv6 Support"    →  #ipv4ipv6-support
"Getting Started (v5)" →  #getting-started-v5
```

The validator replicates this algorithm to validate anchors.

## Troubleshooting

### "Broken markdown link: target not found"

**Problem**: Link points to a file that doesn't exist.

**Solutions:**
1. Check if the file exists with a different name
2. Check if you included directory prefixes (remove them)
3. Create the missing file
4. Fix the link to point to the correct file

### "Anchor not found in target file"

**Problem**: Link includes `#anchor` but the target file doesn't have that header.

**Solutions:**
1. Check the exact header text in the target file
2. Remember: GitHub converts headers to lowercase and replaces spaces with hyphens
3. Special characters are removed from anchors
4. Use the validator to see what anchors exist in the target file

### Pre-commit hook blocks my commit

**Problem**: You're trying to commit but the hook finds broken links.

**Solutions:**
1. **Best**: Fix the broken links shown in the error message
2. Run `python3 scripts/validate-wiki-links.py` to see all errors
3. Use `scripts/fix-wiki-links.py` to auto-fix common issues
4. **Not recommended**: Bypass with `git commit --no-verify`

## Development

### Running tests

```bash
# Test validator on current directory
python3 scripts/validate-wiki-links.py .

# Test link fixer (dry run)
python3 scripts/fix-wiki-links.py --dry-run
```

### Extending the validator

To add new validation rules, edit `validate-wiki-links.py`:

1. Add new extraction methods (e.g., `_extract_new_link_type()`)
2. Add validation in `validate_file()`
3. Update error/warning reporting

### Extending the fixer

To add new auto-fix rules, edit `fix-wiki-links.py`:

1. Add new fixing methods (e.g., `fix_new_pattern()`)
2. Call from `fix_file()`
3. Update statistics tracking

## Files

```
scripts/
├── README.md                    # This file
├── validate-wiki-links.py      # Link validator
└── fix-wiki-links.py           # Link auto-fixer

.git/hooks/
└── pre-commit                  # Git hook (auto-runs validator)
```

## Requirements

- Python 3.10+ (the validator uses the `Path | None` annotation)
- No external dependencies (uses only standard library)

## License

Same as ExaBGP (BSD 3-Clause)

---

**Questions or issues?** File an issue on GitHub or ask in the ExaBGP Slack.
