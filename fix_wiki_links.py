#!/usr/bin/env python3
"""
Fix internal wiki links to use correct GitHub wiki page names.

GitHub wikis have a flat structure where page names use hyphens instead of
directory separators. This script converts relative paths to flat page names.
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

# Base directory for wiki
WIKI_DIR = Path("/Users/thomas/Code/github.com/exa-networks/exabgp/common/wiki")

def build_page_map() -> Dict[str, str]:
    """Build mapping from short names to full flat page names."""
    page_map = {}

    # Find all .md files
    for md_file in WIKI_DIR.rglob("*.md"):
        # Skip .claude directory
        if ".claude" in md_file.parts:
            continue

        # Get relative path from wiki root
        rel_path = md_file.relative_to(WIKI_DIR)

        # Get the page name without .md extension
        parts = list(rel_path.parts)
        parts[-1] = parts[-1].replace(".md", "")

        # Short name (just filename without extension)
        short_name = parts[-1]

        # Full flat name depends on directory structure
        if len(parts) == 1:
            # Root level file
            flat_name = short_name
        elif len(parts) == 2:
            # One level deep: Category/Page -> Category-Page
            flat_name = f"{parts[0]}-{parts[1]}"
        elif len(parts) == 3:
            # Two levels deep: Category/Subcategory/Page -> Category-Subcategory-Page
            flat_name = f"{parts[0]}-{parts[1]}-{parts[2]}"
        else:
            # More levels (shouldn't happen but handle it)
            flat_name = "-".join(parts)

        # Add multiple mappings for flexibility
        page_map[short_name] = flat_name

        # Also map full relative path
        relative_with_dashes = "-".join(parts)
        page_map[relative_with_dashes] = flat_name

        # Map the flat name to itself (for already correct links)
        page_map[flat_name] = flat_name

    return page_map

def find_links(content: str) -> List[Tuple[str, str]]:
    """Find all markdown links in content. Returns list of (full_match, target)."""
    # Match [text](target) but exclude external links and anchors
    pattern = r'\[([^\]]+)\]\(([^)]+)\)'

    links = []
    for match in re.finditer(pattern, content):
        full_match = match.group(0)
        target = match.group(2)

        # Skip external links
        if target.startswith(('http://', 'https://', '#')):
            continue

        # Skip anchors in links (e.g., "Page#section" -> keep "Page" part)
        # We'll handle this specially

        links.append((full_match, target))

    return links

def fix_link_target(target: str, page_map: Dict[str, str]) -> str:
    """Convert a link target to the correct flat page name."""
    # Handle anchor links (#section)
    if '#' in target:
        page_part, anchor_part = target.split('#', 1)
        # Fix the page part, keep the anchor
        fixed_page = fix_link_target(page_part, page_map) if page_part else page_part
        return f"{fixed_page}#{anchor_part}"

    # Remove .md extension if present
    target_clean = target.replace('.md', '')

    # Try direct lookup
    if target_clean in page_map:
        return page_map[target_clean]

    # Try with different path separators replaced
    target_normalized = target_clean.replace('/', '-').replace('\\', '-')
    if target_normalized in page_map:
        return page_map[target_normalized]

    # If not found, return original (external link or already correct)
    return target

def fix_file_links(file_path: Path, page_map: Dict[str, str]) -> Tuple[int, List[str]]:
    """Fix all internal wiki links in a file. Returns (count_fixed, examples)."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original_content = content
    links = find_links(content)

    fixes = []
    for full_match, target in links:
        fixed_target = fix_link_target(target, page_map)

        if fixed_target != target:
            # Extract the link text
            link_text_match = re.match(r'\[([^\]]+)\]', full_match)
            link_text = link_text_match.group(1) if link_text_match else ''

            # Create new link
            new_link = f"[{link_text}]({fixed_target})"

            # Replace in content
            content = content.replace(full_match, new_link)

            # Record the fix
            fixes.append(f"  {target} → {fixed_target}")

    # Write back if changed
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

    return len(fixes), fixes

def main():
    """Main function."""
    print("Building page name mapping...")
    page_map = build_page_map()
    print(f"Found {len(page_map)} page mappings\n")

    print("Processing markdown files...\n")

    total_files = 0
    total_fixes = 0
    all_examples = []

    # Process all .md files
    for md_file in sorted(WIKI_DIR.rglob("*.md")):
        # Skip .claude directory
        if ".claude" in md_file.parts:
            continue

        # Skip the script itself
        if md_file.name == "fix_wiki_links.py":
            continue

        rel_path = md_file.relative_to(WIKI_DIR)

        count, examples = fix_file_links(md_file, page_map)

        if count > 0:
            total_files += 1
            total_fixes += count
            print(f"✓ {rel_path}: {count} links fixed")
            all_examples.extend(examples[:3])  # Keep first 3 examples from each file

    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Total files processed: {total_files}")
    print(f"Total links fixed: {total_fixes}")

    if all_examples:
        print(f"\nExample fixes (first 20):")
        for example in all_examples[:20]:
            print(example)

    print("\nDone!")

if __name__ == "__main__":
    main()
