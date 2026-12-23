#!/bin/bash
# Conformance tests for the regenerated plain_parser Python package (install-inline variant).
#
# Usage: run_conformance_tests_python.sh <build_folder> <conformance_tests_folder>
# Exit codes: 69 unrecoverable error, 1 no tests found, otherwise the exit code of pytest.

UNRECOVERABLE_ERROR_EXIT_CODE=69

banner() { printf '\n===== %s =====\n' "$1"; }

banner "[1/8] Toolchain check"
if command -v python3 >/dev/null 2>&1; then
  PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_CMD="python"
else
  echo "Error: Python interpreter not found on PATH ($PATH)."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Python: $(command -v "$PYTHON_CMD")"
"$PYTHON_CMD" --version
if ! "$PYTHON_CMD" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Error: Python 3.11 or later is required."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi

banner "[2/8] Argument validation"
if [ -z "$1" ] || [ -z "$2" ]; then
  echo "Error: build folder and conformance tests folder are required."
  echo "Usage: $0 <build_folder> <conformance_tests_folder>"
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Build folder: $1"

banner "[3/8] Resolve the conformance tests folder"
case "$2" in
  /*) CONFORMANCE_TESTS_FOLDER="$2" ;;
  *)  CONFORMANCE_TESTS_FOLDER="$(pwd)/$2" ;;
esac
echo "Conformance tests folder: $CONFORMANCE_TESTS_FOLDER"

banner "[4/8] Working directory setup (install-inline variant)"
# $1 may be an absolute path, so only its basename is used.
WORKING_FOLDER="/tmp/python_$(basename "$1")"
trap 'rm -rf "$WORKING_FOLDER"' EXIT
rm -rf "$WORKING_FOLDER"
mkdir -p "$WORKING_FOLDER"
echo "Working folder: $WORKING_FOLDER"

banner "[5/8] Copy the build"
echo "+ cp -R $1/. $WORKING_FOLDER"
cp -R "$1"/. "$WORKING_FOLDER"

banner "[6/8] Enter the working directory"
if ! cd "$WORKING_FOLDER"; then
  echo "Error: cannot enter '$WORKING_FOLDER'."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Now in: $(pwd)"

banner "[7/8] Install dependencies into ./.venv"
start_time=$(date +%s)
echo "+ $PYTHON_CMD -m venv .venv"
if ! "$PYTHON_CMD" -m venv .venv; then
  echo "Error: could not create the virtual environment at $(pwd)/.venv."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "+ ./.venv/bin/pip install --upgrade pip"
./.venv/bin/pip install --upgrade pip || exit $?
echo "+ ./.venv/bin/pip install -e . pytest"
./.venv/bin/pip install -e . pytest || exit $?
echo "Requirements setup completed in $(( $(date +%s) - start_time )) seconds"

banner "[8/8] Run the conformance tests"
# The venv's bin folder is first on PATH, so the tests find the installed `plain-parser` command.
export PATH="$(pwd)/.venv/bin:$PATH"
TEST_COMMAND="./.venv/bin/python -m pytest $CONFORMANCE_TESTS_FOLDER -v -p no:cacheprovider --basetemp=./.pytest_tmp"
echo "+ $TEST_COMMAND"
output=$(PYTHONDONTWRITEBYTECODE=1 ./.venv/bin/python -m pytest "$CONFORMANCE_TESTS_FOLDER" -v -p no:cacheprovider --basetemp=./.pytest_tmp 2>&1)
exit_code=$?
echo "$output"

# pytest exits with 5 when it collects no tests.
if [ $exit_code -eq 5 ] || echo "$output" | grep -q "no tests ran"; then
  echo
  echo "Error: No conformance tests discovered in $CONFORMANCE_TESTS_FOLDER."
  exit 1
fi

echo
echo "Summary: install-inline variant, '$TEST_COMMAND' in $WORKING_FOLDER, exit code $exit_code"
exit $exit_code
