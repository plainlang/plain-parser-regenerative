#!/usr/bin/env bash
# Setup script of the regeneration job. regenerate.yaml names it with the key "setup".
# The job runs it from the repository root before the agent starts.
# It installs the Python packages of the parser, with the versions of template/python/base/pyproject.toml.
# pyro needs this, because pyro installs no package. turri installs the packages with the test scripts.
set -euo pipefail

pip install python-liquid2==0.4.0 mistletoe==1.6.0 pyyaml==6.0.3 pytest==9.1.1
