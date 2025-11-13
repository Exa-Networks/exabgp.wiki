#!/usr/bin/env python3
"""
Fix GitHub wiki markdown links to use correct format.

GitHub Wiki Link Format:
- Correct: [Text](Page-Name) or [[Page-Name]]
- Wrong: [Text](Directory-Page-Name) or [Text](Directory/Page-Name)

This script converts directory-based links to simple page names.
"""

import os
import re
import sys
from pathlib import Path
from collections import defaultdict

class WikiLinkFixer:
    def __init__(self, wiki_dir: str, dry_run: bool = False):
        self.wiki_dir = Path(wiki_dir).resolve()
        self.dry_run = dry_run
        self.fixes = defaultdict(int)
        self.file_map = self._build_file_map()

    def _build_file_map(self):
        """Build mapping of potential link names to actual filenames."""
        file_map = {}

        for root, dirs, files in os.walk(self.wiki_dir):
            # Skip hidden directories
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for file in files:
                if file.endswith('.md'):
                    file_path = Path(root) / file
                    rel_path = file_path.relative_to(self.wiki_dir)

                    # Get the page name (filename without .md)
                    page_name = file_path.stem

                    # Map: actual page name -> page name
                    file_map[page_name] = page_name

                    # Map: directory-prefixed versions -> actual page name
                    # E.g., "Getting-Started-Quick-Start" -> "Quick-Start"
                    #       "Use-Cases-DDoS-Mitigation" -> "DDoS-Mitigation"
                    #       "Address-Families-FlowSpec-FlowSpec-Overview" -> "FlowSpec-Overview"
                    parts = str(rel_path.with_suffix('')).split('/')
                    if len(parts) > 1:
                        # Create compound name from directory + filename
                        # E.g., "Getting-Started/Quick-Start" -> "Getting-Started-Quick-Start"
                        compound = '-'.join(parts)
                        file_map[compound] = page_name

                        # Also handle double directory case
                        # E.g., "Address-Families/FlowSpec/FlowSpec-Overview" -> "Address-Families-FlowSpec-FlowSpec-Overview"
                        if len(parts) > 2:
                            compound_full = '-'.join(parts)
                            file_map[compound_full] = page_name

                    # Map: with path separators -> actual page name
                    # E.g., "API/API-Commands" -> "API-Commands"
                    path_version = str(rel_path.with_suffix(''))
                    file_map[path_version] = page_name

        return file_map

    def fix_markdown_links(self, content: str) -> str:
        """Fix markdown-style links [text](url)."""

        def replace_link(match):
            link_text = match.group(1)
            url = match.group(2)

            # Skip external links
            if url.startswith(('http://', 'https://', 'mailto:', 'ftp://', '#')):
                return match.group(0)

            # Extract anchor if present
            if '#' in url:
                url_part, anchor = url.split('#', 1)
                has_anchor = True
            else:
                url_part = url
                anchor = ''
                has_anchor = False

            original_url = url_part

            # Look up the correct page name in our file map
            if url_part in self.file_map:
                correct_name = self.file_map[url_part]

                # Only fix if it's different
                if correct_name != url_part:
                    new_url = correct_name + (f'#{anchor}' if has_anchor else '')
                    self.fixes['markdown_links'] += 1
                    return f'[{link_text}]({new_url})'

            return match.group(0)

        # Pattern: [text](url)
        pattern = r'\[([^\]]+)\]\(([^\)]+)\)'
        return re.sub(pattern, replace_link, content)

    def fix_file(self, file_path: Path) -> bool:
        """Fix links in a single file. Returns True if changes were made."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                original = f.read()
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return False

        # Fix links
        fixed = self.fix_markdown_links(original)

        # Check if changes were made
        if fixed != original:
            if not self.dry_run:
                try:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(fixed)
                except Exception as e:
                    print(f"Error writing {file_path}: {e}")
                    return False

            return True

        return False

    def fix_all(self):
        """Fix all markdown files in the wiki."""
        md_files = []
        for root, dirs, files in os.walk(self.wiki_dir):
            # Skip hidden directories
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for file in files:
                if file.endswith('.md'):
                    md_files.append(Path(root) / file)

        print(f"{'[DRY RUN] ' if self.dry_run else ''}Fixing links in {len(md_files)} markdown files...")
        print()

        files_changed = 0
        for file_path in sorted(md_files):
            if self.fix_file(file_path):
                rel_path = file_path.relative_to(self.wiki_dir)
                print(f"  ✏️  {rel_path}")
                files_changed += 1

        print()
        print("─" * 60)
        print(f"Files changed: {files_changed}")
        print(f"Markdown links fixed: {self.fixes['markdown_links']}")

        if self.dry_run:
            print()
            print("This was a DRY RUN. No files were modified.")
            print("Run without --dry-run to apply changes.")


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Fix GitHub wiki markdown links')
    parser.add_argument('wiki_dir', nargs='?', default='.',
                        help='Wiki directory (default: current directory)')
    parser.add_argument('--dry-run', action='store_true',
                        help='Show what would be changed without modifying files')

    args = parser.parse_args()

    # Validate directory
    if not os.path.isdir(args.wiki_dir):
        print(f"Error: Directory '{args.wiki_dir}' does not exist")
        sys.exit(1)

    # Create fixer and run
    fixer = WikiLinkFixer(args.wiki_dir, dry_run=args.dry_run)
    fixer.fix_all()


if __name__ == '__main__':
    main()
