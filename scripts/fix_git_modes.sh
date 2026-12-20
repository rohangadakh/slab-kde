#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.." || exit 1
MODE="${1:-apply}"
case "$MODE" in
  apply|--apply) ;;
  --dry-run|--check) MODE="dry" ;;
  *) echo "Usage: bash scripts/fix_git_modes.sh [--dry-run|--check]" >&2; exit 2 ;;
esac
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "fix_git_modes: not inside a git work tree" >&2
  exit 1
fi
exec_count=0
plain_count=0
wrong_exec=0
wrong_plain=0
while IFS= read -r f; do
  case "$f" in
    install.sh|uninstall.sh|scripts/*.sh)
      exec_count=$((exec_count + 1))
      cur="$(git ls-files -s -- "$f" | awk '{print $1}')"
      if [ "$cur" != "100755" ]; then
        wrong_exec=$((wrong_exec + 1))
        if [ "$MODE" = "dry" ]; then
          echo "would set 100755 $f"
        else
          git update-index --chmod=+x -- "$f" || exit 1
          chmod +x "$f" 2>/dev/null || true
        fi
      fi
      ;;
    scripts/*.py|dist/plasmoids/*/contents/scripts/*.py)
      exec_count=$((exec_count + 1))
      cur="$(git ls-files -s -- "$f" | awk '{print $1}')"
      if [ "$cur" != "100755" ]; then
        wrong_exec=$((wrong_exec + 1))
        if [ "$MODE" = "dry" ]; then
          echo "would set 100755 $f"
        else
          git update-index --chmod=+x -- "$f" || exit 1
          chmod +x "$f" 2>/dev/null || true
        fi
      fi
      ;;
    *)
      plain_count=$((plain_count + 1))
      cur="$(git ls-files -s -- "$f" | awk '{print $1}')"
      if [ "$cur" != "100644" ]; then
        wrong_plain=$((wrong_plain + 1))
        if [ "$MODE" = "dry" ]; then
          echo "would set 100644 $f"
        else
          git update-index --chmod=-x -- "$f" || exit 1
          chmod -x "$f" 2>/dev/null || true
        fi
      fi
      ;;
  esac
done <<EOF
$(git ls-files)
EOF
echo "fix_git_modes: exec_scripts=$exec_count plain_files=$plain_count wrong_exec=$wrong_exec wrong_plain=$wrong_plain mode=$MODE"
if [ "$MODE" = "dry" ] && { [ "$wrong_exec" -gt 0 ] || [ "$wrong_plain" -gt 0 ]; }; then
  exit 1
fi
exit 0
