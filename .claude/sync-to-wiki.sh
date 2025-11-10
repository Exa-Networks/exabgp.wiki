#!/bin/bash
# Sync documentation from /common/wiki to /wiki repository
# GitHub wikis require flat structure with hyphens instead of slashes

cd /Users/thomas/Code/github.com/exa-networks/exabgp/common/wiki

find . -type f -name "*.md" -not -path "./.claude/*" -not -name "DOCUMENTATION-PLAN.md" -not -name "sync-to-wiki.sh" | while read -r file; do
  # Remove leading ./
  file="${file#./}"

  # Convert directory/file.md to directory-file.md format for GitHub wiki
  target=$(echo "$file" | sed 's|/|-|g')

  echo "Copying $file -> $target"
  cp "$file" "/Users/thomas/Code/github.com/exa-networks/exabgp/wiki/$target"
done

echo ""
echo "Sync complete!"
echo "Next steps:"
echo "  cd /Users/thomas/Code/github.com/exa-networks/exabgp/wiki"
echo "  git status"
echo "  git add ."
echo "  git commit -m 'Documentation: Comprehensive wiki update'"
echo "  git push"
