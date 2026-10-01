#!/usr/bin/env python3
"""
Validate internal wiki links in markdown files.

This script checks that all internal wiki links in markdown files point to
existing files or valid anchors within the wiki.

GitHub Wiki Link Formats:
- [[Page-Name]] - links to Page-Name.md
- [[Page-Name#anchor]] - links to anchor in Page-Name.md
- [[Link Text|Page-Name]] - links to Page-Name.md with custom text
- [Link Text](Page-Name) - standard markdown link
- [Link Text](Page-Name#anchor) - standard markdown with anchor
- [Link Text](../Page-Name) - relative path
- [Link Text](./Page-Name) - relative path
"""

import os
import re
import sys
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set, Tuple

class WikiLinkValidator:
    def __init__(self, wiki_dir: str):
        self.wiki_dir = Path(wiki_dir).resolve()
        self.errors = defaultdict(list)
        self.warnings = defaultdict(list)
        self.all_files = self._get_all_markdown_files()
        self.all_pages = self._get_all_page_names()

    def _get_all_markdown_files(self) -> Set[Path]:
        """Get all markdown files in the wiki directory."""
        md_files = set()
        for root, dirs, files in os.walk(self.wiki_dir):
            # Skip hidden directories and .claude directory
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for file in files:
                if file.endswith('.md'):
                    md_files.add(Path(root) / file)
        return md_files

    def _get_all_page_names(self) -> Dict[str, Path]:
        """Create mapping of page names to file paths."""
        pages = {}
        for file_path in self.all_files:
            # Get relative path from wiki root
            rel_path = file_path.relative_to(self.wiki_dir)

            # Page name without extension
            page_name = file_path.stem
            pages[page_name] = file_path

            # Also store the relative path format
            rel_path_no_ext = str(rel_path.with_suffix(''))
            pages[rel_path_no_ext] = file_path

        return pages

    def _remove_code_blocks(self, content: str) -> str:
        """
        Remove code blocks from markdown content to avoid false positives.
        Removes both fenced code blocks (```) and indented code blocks.
        """
        # Remove fenced code blocks (``` or ~~~)
        # Pattern matches:
        # - ``` or ~~~ (opening fence)
        # - optional language identifier
        # - any content (including newlines)
        # - closing fence
        content = re.sub(r'^```[^\n]*\n.*?^```', '', content, flags=re.MULTILINE | re.DOTALL)
        content = re.sub(r'^~~~[^\n]*\n.*?^~~~', '', content, flags=re.MULTILINE | re.DOTALL)

        # Remove inline code (backticks)
        # This prevents `[link](url)` from being validated
        # A span opens and closes with the same number of backticks, ``like this``, on one line
        content = re.sub(r'(`+)[^`\n]+\1', '', content)

        # Remove indented code blocks (4 spaces or 1 tab)
        # This is more complex as we need to handle consecutive lines
        lines = content.split('\n')
        result_lines = []
        in_code_block = False

        for line in lines:
            # Check if line is indented (starts with 4 spaces or tab)
            if line.startswith('    ') or line.startswith('\t'):
                in_code_block = True
                continue
            elif line.strip() == '' and in_code_block:
                # Blank line might be part of code block, skip it
                continue
            else:
                in_code_block = False
                result_lines.append(line)

        return '\n'.join(result_lines)

    def _extract_wiki_style_links(self, content: str) -> List[Tuple[str, str, str]]:
        """
        Extract [[wiki-style]] links from markdown content.
        Returns list of (full_match, page_name, anchor)
        """
        links = []
        # Pattern: [[Page-Name]], [[Page-Name#anchor]], [[Text|Page-Name]], [[Text|Page-Name#anchor]]
        pattern = r'\[\[([^\]]+)\]\]'

        for match in re.finditer(pattern, content):
            full_match = match.group(0)
            link_content = match.group(1)

            # Check for custom text format: [[Text|Page-Name]]
            if '|' in link_content:
                _, page_part = link_content.split('|', 1)
            else:
                page_part = link_content

            # Split anchor if present
            if '#' in page_part:
                page_name, anchor = page_part.split('#', 1)
            else:
                page_name = page_part
                anchor = ''

            links.append((full_match, page_name.strip(), anchor.strip()))

        return links

    def _extract_markdown_links(self, content: str) -> List[Tuple[str, str, str, str]]:
        """
        Extract [text](url) markdown links from content.
        Returns list of (full_match, link_text, url, anchor)
        Only returns internal wiki links (not http/https/mailto etc)
        """
        links = []
        # Pattern: [text](url)
        pattern = r'\[([^\]]+)\]\(([^\)]+)\)'

        for match in re.finditer(pattern, content):
            full_match = match.group(0)
            link_text = match.group(1)
            url = match.group(2)

            # Skip external links
            if url.startswith(('http://', 'https://', 'mailto:', 'ftp://', '#')):
                continue

            # Skip image links (already handled separately if needed)
            if link_text.startswith('!'):
                continue

            # Split anchor if present
            if '#' in url:
                page_path, anchor = url.split('#', 1)
            else:
                page_path = url
                anchor = ''

            links.append((full_match, link_text, page_path.strip(), anchor.strip()))

        return links

    def _resolve_page_path(self, current_file: Path, link_path: str) -> Path | None:
        """
        Resolve a link path relative to current file.
        Returns absolute path to the target file, or None if not found.
        """
        # Clean the path
        link_path = link_path.strip()

        # GitHub wiki format without .md extension
        if not link_path.endswith('.md'):
            link_path_with_ext = link_path + '.md'
        else:
            link_path_with_ext = link_path

        # If it's just a page name (no path separators), look in all pages
        if '/' not in link_path and not link_path.startswith('.'):
            page_name = link_path.replace('.md', '')
            if page_name in self.all_pages:
                return self.all_pages[page_name]
            return None

        # Otherwise resolve relative to current file
        current_dir = current_file.parent

        # Try with and without .md extension
        for path_variant in [link_path_with_ext, link_path]:
            target_path = (current_dir / path_variant).resolve()

            # Check if it exists
            if target_path.exists() and target_path.is_file():
                return target_path

            # Also try relative to wiki root
            target_path = (self.wiki_dir / path_variant).resolve()
            if target_path.exists() and target_path.is_file():
                return target_path

        return None

    def _extract_anchors(self, file_path: Path) -> Set[str]:
        """Extract all anchor IDs from a markdown file (headers and HTML anchors)."""
        anchors = set()

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Extract HTML anchor tags: <a name="anchor-id"></a> or <a id="anchor-id"></a>
            html_anchor_pattern = r'<a\s+(?:name|id)=["\']([^"\']+)["\']'
            for match in re.finditer(html_anchor_pattern, content, re.IGNORECASE):
                anchor_id = match.group(1)
                anchors.add(anchor_id)

            # Extract markdown headers
            header_pattern = r'^#{1,6}\s+(.+)$'
            for match in re.finditer(header_pattern, content, re.MULTILINE):
                header_text = match.group(1)
                # Convert to GitHub-style anchor
                anchor = self._text_to_anchor(header_text)
                anchors.add(anchor)
        except Exception as e:
            # Silently skip files that can't be read
            pass

        return anchors

    def _text_to_anchor(self, text: str) -> str:
        """Convert header text to GitHub-style anchor ID."""
        # Remove markdown formatting
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # Remove links
        text = re.sub(r'[*`]', '', text)  # Remove formatting

        # Convert to lowercase
        text = text.lower().strip()

        # Remove punctuation as GitHub does: letters, digits, underscores, hyphens and spaces stay
        text = re.sub(r'[^\w\- ]', '', text)

        # Replace each space with a hyphen, without collapsing them: "A & B" becomes "a--b"
        text = text.replace(' ', '-')

        return text

    def validate_file(self, file_path: Path) -> bool:
        """Validate all links in a single markdown file. Returns True if valid."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            self.errors[file_path].append(f"Cannot read file: {e}")
            return False

        has_errors = False

        # Remove code blocks to avoid false positives
        content_without_code = self._remove_code_blocks(content)

        # Check wiki-style links [[Page-Name]]
        wiki_links = self._extract_wiki_style_links(content_without_code)
        for full_match, page_name, anchor in wiki_links:
            # Check if page exists
            target_file = self._resolve_page_path(file_path, page_name)

            if target_file is None:
                self.errors[file_path].append(
                    f"Broken wiki link: {full_match} - page '{page_name}' not found"
                )
                has_errors = True
            elif anchor:
                # Check if anchor exists
                anchors = self._extract_anchors(target_file)
                if anchor not in anchors:
                    self.warnings[file_path].append(
                        f"Wiki link {full_match} - anchor '#{anchor}' not found in {target_file.name}"
                    )

        # Check markdown-style links [text](url)
        md_links = self._extract_markdown_links(content_without_code)
        for full_match, link_text, url, anchor in md_links:
            # Check if page exists
            target_file = self._resolve_page_path(file_path, url)

            if target_file is None:
                self.errors[file_path].append(
                    f"Broken markdown link: {full_match} - target '{url}' not found"
                )
                has_errors = True
            elif anchor:
                # Check if anchor exists
                anchors = self._extract_anchors(target_file)
                if anchor not in anchors:
                    self.warnings[file_path].append(
                        f"Markdown link [{link_text}]({url}#{anchor}) - anchor '#{anchor}' not found in {target_file.name}"
                    )

        return not has_errors

    def validate_all(self) -> bool:
        """Validate all markdown files in the wiki. Returns True if all valid."""
        print(f"Validating {len(self.all_files)} markdown files in {self.wiki_dir}")
        print()

        all_valid = True
        for file_path in sorted(self.all_files):
            rel_path = file_path.relative_to(self.wiki_dir)
            if not self.validate_file(file_path):
                all_valid = False

        return all_valid

    def print_report(self):
        """Print validation report."""
        if not self.errors and not self.warnings:
            print("✅ All wiki links are valid!")
            return

        if self.errors:
            print("❌ ERRORS FOUND:")
            print()
            for file_path in sorted(self.errors.keys()):
                rel_path = file_path.relative_to(self.wiki_dir)
                print(f"  {rel_path}:")
                for error in self.errors[file_path]:
                    print(f"    • {error}")
                print()

        if self.warnings:
            print("⚠️  WARNINGS:")
            print()
            for file_path in sorted(self.warnings.keys()):
                rel_path = file_path.relative_to(self.wiki_dir)
                print(f"  {rel_path}:")
                for warning in self.warnings[file_path]:
                    print(f"    • {warning}")
                print()

        # Summary
        print("─" * 60)
        print(f"Files with errors: {len(self.errors)}")
        print(f"Files with warnings: {len(self.warnings)}")
        print(f"Total errors: {sum(len(e) for e in self.errors.values())}")
        print(f"Total warnings: {sum(len(w) for w in self.warnings.values())}")


def main():
    # Get wiki directory from command line or use current directory
    if len(sys.argv) > 1:
        wiki_dir = sys.argv[1]
    else:
        wiki_dir = os.getcwd()

    # Validate wiki directory exists
    if not os.path.isdir(wiki_dir):
        print(f"Error: Directory '{wiki_dir}' does not exist")
        sys.exit(1)

    # Create validator and run
    validator = WikiLinkValidator(wiki_dir)
    all_valid = validator.validate_all()
    validator.print_report()

    # Exit with error code if validation failed
    if not all_valid:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()
