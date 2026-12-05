#!/usr/bin/env bash
# Fresh-clone check: clone the committed repo and follow the README setup with no API key.
#
#   bash scripts/fresh_clone_check.sh [--keep]
#
# Runs in Git Bash on Windows (the README's platform). Steps, each reported PASS/FAIL:
#   1. git clone of the committed HEAD into $TEMP/offer-ready-check (uncommitted work is not checked)
#   2. nothing private is in the clone (.env, profile data, non-public jobs or eval data)
#   3. scripts/setup.ps1 creates the venv, installs Python packages and web dependencies. Its home is
#      redirected into the clone, so your real ~/.codex is never touched; codex login is expected to
#      report MISSING there (no key), which is not a failure of this check.
#   4. the unit tests pass with fake models and no OPENAI_API_KEY
#   5. npm run build succeeds
# Exit 0 if every step passes, 1 otherwise. --keep leaves the clone for inspection.

set -u

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
temp_root="${TEMP:-${TMPDIR:-/tmp}}"
check_dir="$(cd "$temp_root" && pwd)/offer-ready-check"
keep=0
[ "${1:-}" = "--keep" ] && keep=1
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
    exit 0
fi

failures=0
report() {  # report <PASS|FAIL> <step> [detail]
    printf '%-4s  %s %s\n' "$1" "$2" "${3:-}"
    [ "$1" = "FAIL" ] && failures=$((failures + 1))
}

rm -rf "$check_dir"

# 1. Clone
if git clone --quiet "$repo_root" "$check_dir" 2>/dev/null; then
    report PASS "clone" "$(git -C "$check_dir" log -1 --format='%h %s')"
else
    report FAIL "clone" "git clone failed"
    exit 1
fi
cd "$check_dir" || exit 1

# 2. Nothing private is tracked
private="$(git ls-files | grep -E '^\.env$|^profile/' ; git ls-files jobs eval_data | grep -v -- '-public/' | grep -v '/\.gitkeep$')"
if [ -z "$private" ]; then
    report PASS "nothing private tracked"
else
    report FAIL "nothing private tracked" "$(echo "$private" | head -5 | tr '\n' ' ')"
fi

# 3. Setup, with a throwaway home so ~/.codex stays untouched
mkdir -p "$check_dir/.check-home"
setup_log="$check_dir/.check-setup.log"
USERPROFILE="$(cygpath -w "$check_dir/.check-home")" HOME="$check_dir/.check-home" \
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup.ps1 > "$setup_log" 2>&1
for item in venv pip npm; do
    if grep -qE "^\[(ok|created|installed) *\] $item\b" "$setup_log"; then
        report PASS "setup: $item"
    else
        report FAIL "setup: $item" "see $setup_log"
    fi
done
grep -E "MISSING|ACTION" "$setup_log" | sed 's/^/      note: /'

# 4. Unit tests: fake models, no key, no network
if [ -x .venv/Scripts/python.exe ]; then
    python_bin=.venv/Scripts/python.exe
else
    python_bin=.venv/bin/python
fi
test_output="$(env -u OPENAI_API_KEY OFFER_READY_FAKE_MODELS=1 "$python_bin" -m pytest -q 2>&1 | tail -1)"
if echo "$test_output" | grep -qE "passed" && ! echo "$test_output" | grep -qE "failed|error"; then
    report PASS "unit tests" "$test_output"
else
    report FAIL "unit tests" "$test_output"
fi

# 5. Web build
if (cd web && npm run build > "$check_dir/.check-build.log" 2>&1); then
    report PASS "npm run build"
else
    report FAIL "npm run build" "see $check_dir/.check-build.log"
fi

if [ "$failures" -eq 0 ] && [ "$keep" -eq 0 ]; then
    cd "$repo_root" && rm -rf "$check_dir"
fi
echo
if [ "$failures" -eq 0 ]; then
    echo "fresh-clone check: all steps pass"
    exit 0
fi
echo "fresh-clone check: $failures step(s) failed; the clone is kept at $check_dir"
exit 1
