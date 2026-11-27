#!/bin/sh
# Installs a Git pre-commit hook that runs the secret check before every commit.
cd "$(git rev-parse --show-toplevel)" || exit 1
cat > .git/hooks/pre-commit <<'HOOK'
#!/bin/sh
python3 scripts/check_secrets.py --staged || { echo "Commit stopped. Remove the secret or private file and try again."; exit 1; }
HOOK
chmod +x .git/hooks/pre-commit
echo "Secret check installed as a pre-commit hook."
