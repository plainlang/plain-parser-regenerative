#!/bin/bash
# Unit tests for the regenerated plain_parser Python package.
#
# Usage: run_unittests_python.sh <build_folder>
# Exit codes: 1 bad usage, 2 cannot enter the working folder, 69 Python missing,
# otherwise the exit code of the install or of pytest.

banner() { printf '\n===== %s =====\n' "$1"; }

banner "[1/7] Toolchain check"
if command -v python3 >/dev/null 2>&1; then
  PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_CMD="python"
else
  echo "Error: Python interpreter not found on PATH ($PATH)."
  exit 69
fi
echo "Python: $(command -v "$PYTHON_CMD")"
"$PYTHON_CMD" --version
if ! "$PYTHON_CMD" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Error: Python 3.11 or later is required."
  exit 69
fi

banner "[2/7] Argument validation"
if [ -z "$1" ]; then
  echo "Error: No build folder provided."
  echo "Usage: $0 <build_folder>"
  exit 1
fi
echo "Build folder: $1"

banner "[3/7] Working directory setup"
# $1 may be an absolute path, so only its basename is used.
WORKING_FOLDER="/tmp/python_$(basename "$1")"
trap 'rm -rf "$WORKING_FOLDER"' EXIT
rm -rf "$WORKING_FOLDER"
mkdir -p "$WORKING_FOLDER"
echo "Working folder: $WORKING_FOLDER"

banner "[4/7] Copy the build"
echo "+ cp -R $1/. $WORKING_FOLDER"
cp -R "$1"/. "$WORKING_FOLDER"

banner "[5/7] Enter the working directory"
if ! cd "$WORKING_FOLDER"; then
  echo "Error: cannot enter '$WORKING_FOLDER'."
  exit 2
fi
echo "Now in: $(pwd)"

banner "[6/7] Install dependencies into ./.venv"
echo "+ $PYTHON_CMD -m venv .venv"
"$PYTHON_CMD" -m venv .venv || exit $?
echo "+ ./.venv/bin/pip install --upgrade pip"
./.venv/bin/pip install --upgrade pip || exit $?
echo "+ ./.venv/bin/pip install -e . pytest"
if ! ./.venv/bin/pip install -e . pytest; then
  code=$?
  echo "Error: install failed in $(pwd) (pyproject.toml present: $([ -f pyproject.toml ] && echo yes || echo no))."
  exit $code
fi

banner "[7/7] Run the unit tests"
echo "+ ./.venv/bin/python -m pytest tests -v"
./.venv/bin/python -m pytest tests -v
exit_code=$?
echo
echo "Summary: './.venv/bin/python -m pytest tests -v' in $WORKING_FOLDER, exit code $exit_code"
exit $exit_code
