#!/usr/bin/env bash
# Downloads the ROBOT jar. Idempotent.
#
# Pinned to an exact release: `latest` made the build depend on whatever
# ontodev happened to have released that day, so two checkouts of the same
# commit could produce different ontologies.
set -euo pipefail

ROBOT_VERSION="1.9.10"

mkdir -p bin
if [ ! -f bin/robot.jar ]; then
  curl -fsSL -o bin/robot.jar \
    "https://github.com/ontodev/robot/releases/download/v${ROBOT_VERSION}/robot.jar"
fi

installed="$(java -jar bin/robot.jar --version)"
echo "$installed"
case "$installed" in
  *"$ROBOT_VERSION"*) ;;
  *) echo "error: expected ROBOT $ROBOT_VERSION, found: $installed" >&2
     echo "       delete bin/robot.jar and rerun to fetch the pinned release." >&2
     exit 1 ;;
esac

# WIDOCO generates the HTML documentation (`make docs-site`). Pinned by version
# and checksum for the same reason as ROBOT.
WIDOCO_VERSION="1.4.26"
WIDOCO_SHA256="6cb1efc20c213206bb2bcf0591a8c73c16c64765acb8ad411225e619b5d77b66"
if [ ! -f bin/widoco.jar ]; then
  curl -fsSL -o bin/widoco.jar \
    "https://github.com/dgarijo/Widoco/releases/download/v${WIDOCO_VERSION}/widoco-${WIDOCO_VERSION}-jar-with-dependencies_JDK-17.jar"
fi
if ! echo "${WIDOCO_SHA256}  bin/widoco.jar" | shasum -a 256 -c - >/dev/null 2>&1; then
  echo "error: bin/widoco.jar does not match the pinned checksum for WIDOCO ${WIDOCO_VERSION}." >&2
  echo "       delete bin/widoco.jar and rerun." >&2
  exit 1
fi
echo "WIDOCO ${WIDOCO_VERSION}"
