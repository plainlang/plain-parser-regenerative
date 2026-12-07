#!/bin/bash
# Unit tests for the regenerated Python plain_parser package.
#
# Usage: run_unittests_python.sh <build_folder>
#   <build_folder>  the renderer's code folder (absolute or relative); read-only.
#
# Exit codes: 1 bad usage, 2 cannot enter the working folder, 69 toolchain or
# install failure, otherwise pytest's exit code, and 1 when the tests pass and the
# message table check fails (0 when both pass).
#
# The gates are pytest tests and, once they pass, check_messages_table.py: the build's table of
# error messages is the topic files' text, and no other module holds message text. That check
# compares data and prints the text it expects, so nothing is left to guess. No lint, format,
# style, type or complexity gate: a renderer loops guessing what a linter wants. pytest's version
# comes from the project's own pyproject.toml ([dev] extra).
#
# The code is staged at /tmp/python_code_<name>, the same path
# prepare_environment_python.sh and the conformance script use, because the venv
# /tmp/python_venv_<name> holds an editable install of it. <name> is the folder's last
# path part, an underscore and the first 12 hex characters of the sha256 of its absolute path. The venv is reused
# while the sha256 of pyproject.toml matches its stamp; prepare_environment_python.sh
# normally does the cold install. Both folders are left in place for the conformance
# runs. A .venv or .git inside the build folder is never copied.
#
# Departures from plain-forge's implement-unit-testing-script, on purpose:
# - The working folder is not deleted on exit: the conformance runs use the same staged code,
#   installed editable into the venv. It is still wiped and copied afresh on every run.
# - The venv lives beside the working folder and is reused until pyproject.toml changes,
#   instead of a fresh install inside the working folder on every run.
# - The folders are named after the build folder's full path, not its last part, since every
#   module's build folder is `code`.

UNRECOVERABLE_ERROR_EXIT_CODE=69
PYTHON_CMD="${PYTHON_CMD:-python3}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

banner() { printf '\n===== %s =====\n' "$1"; }

banner "[1/8] Toolchain check"
if ! command -v "$PYTHON_CMD" >/dev/null 2>&1; then
  echo "Error: '$PYTHON_CMD' not found on PATH ($PATH)."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
echo "Python: $(command -v "$PYTHON_CMD")"
"$PYTHON_CMD" --version
if ! "$PYTHON_CMD" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
  echo "Error: Python 3.11 or later is required."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi

banner "[2/8] Argument validation"
if [ -z "$1" ]; then
  echo "Error: no build folder given."
  echo "Usage: $0 <build_folder>"
  exit 1
fi
if [ ! -d "$1" ]; then
  echo "Error: build folder '$1' does not exist."
  exit 2
fi
SOURCE_FOLDER="$(cd "$1" && pwd)"
echo "Build folder: $SOURCE_FOLDER"
STAGING_NAME="$(basename "$SOURCE_FOLDER")_$(printf '%s' "$SOURCE_FOLDER" | sha256sum | cut -c1-12)"

banner "[3/8] Working directory setup"
WORKING_FOLDER="/tmp/python_code_$STAGING_NAME"
rm -rf "$WORKING_FOLDER"
mkdir -p "$WORKING_FOLDER"
echo "Working folder: $WORKING_FOLDER"

banner "[4/8] Copy the build"
for entry in "$SOURCE_FOLDER"/* "$SOURCE_FOLDER"/.[!.]*; do
  [ -e "$entry" ] || continue
  case "$(basename "$entry")" in .venv|.git) continue ;; esac
  echo "+ cp -R $entry $WORKING_FOLDER/"
  cp -R "$entry" "$WORKING_FOLDER"/
done

banner "[5/8] Enter the working directory"
if ! cd "$WORKING_FOLDER"; then
  echo "Error: cannot enter '$WORKING_FOLDER'."
  exit 2
fi
echo "Now in: $(pwd)"

banner "[6/8] Reuse or install the venv"
if [ ! -f pyproject.toml ]; then
  echo "Error: pyproject.toml not found in $(pwd)."
  exit $UNRECOVERABLE_ERROR_EXIT_CODE
fi
VENV_DIR="/tmp/python_venv_$STAGING_NAME"
STAMP_FILE="$VENV_DIR/.pyproject.sha256"
PYPROJECT_HASH="$(sha256sum pyproject.toml | cut -d' ' -f1)"
echo "Venv: $VENV_DIR"
echo "pyproject.toml sha256: $PYPROJECT_HASH"
if [ -x "$VENV_DIR/bin/python" ] && [ -f "$STAMP_FILE" ] && [ "$(cat "$STAMP_FILE")" = "$PYPROJECT_HASH" ]; then
  echo "Stamp matches; reusing the venv (editable install points at $WORKING_FOLDER)."
else
  echo "No matching stamp; installing."
  rm -rf "$VENV_DIR"
  echo "+ $PYTHON_CMD -m venv $VENV_DIR"
  if ! "$PYTHON_CMD" -m venv "$VENV_DIR"; then
    echo "Error: could not create the virtual environment at $VENV_DIR."
    exit $UNRECOVERABLE_ERROR_EXIT_CODE
  fi
  echo "+ $VENV_DIR/bin/pip install --upgrade pip"
  "$VENV_DIR/bin/pip" install --upgrade pip || exit $UNRECOVERABLE_ERROR_EXIT_CODE
  echo "+ $VENV_DIR/bin/pip install -e .[dev]"
  if ! "$VENV_DIR/bin/pip" install -e ".[dev]"; then
    echo "Error: 'pip install -e .[dev]' failed in $(pwd)."
    exit $UNRECOVERABLE_ERROR_EXIT_CODE
  fi
  echo "$PYPROJECT_HASH" > "$STAMP_FILE"
fi

banner "[7/8] Unit tests"
echo "+ $VENV_DIR/bin/pytest tests -v"
"$VENV_DIR/bin/pytest" tests -v
EXIT_CODE=$?

echo
echo "Summary: 'pytest tests -v' in $WORKING_FOLDER, exit code $EXIT_CODE"
if [ "$EXIT_CODE" -ne 0 ]; then
  exit $EXIT_CODE
fi

banner "[8/8] Message table"
echo "+ $VENV_DIR/bin/python $SCRIPT_DIR/check_messages_table.py $WORKING_FOLDER"
"$VENV_DIR/bin/python" "$SCRIPT_DIR/check_messages_table.py" "$WORKING_FOLDER"
TABLE_EXIT_CODE=$?

echo
echo "Summary: message table check in $WORKING_FOLDER, exit code $TABLE_EXIT_CODE"
exit $TABLE_EXIT_CODE
