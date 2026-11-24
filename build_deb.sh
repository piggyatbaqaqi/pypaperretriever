#!/bin/bash
# Build a Debian package that installs this fork of pypaperretriever
# into skol's virtualenv on production.
#
# The .deb ships the wheel to /opt/skol/wheels/, the directory skol's
# own postinst installs from (pip install /opt/skol/wheels/*.whl), so
# every later skol upgrade keeps this version.  Its postinst also
# installs the wheel into /opt/skol/venv right away when that venv
# exists, so prod picks it up without reinstalling skol.
#
# The .deb version is the wheel version from pyproject.toml, unchanged:
# wheel and deb versions stay in sync.  Bump pyproject.toml to release.
#
# Prerequisites:
#   sudo apt install ruby ruby-dev build-essential python3-build
#   sudo gem install fpm
#
# Usage:
#   ./build_deb.sh            # uses python3.14 (override: PYTHON_BIN=...)
#   sudo dpkg -i deb_dist/python3-pypaperretriever-skol_<version>_all.deb

set -euo pipefail
# Package files and directories as 644/755 whatever the caller's umask:
# dpkg applies directory modes, and /opt must not become group-writable.
umask 022

cd "$(dirname "$0")"

PACKAGE="python3-pypaperretriever-skol"
WHEEL_DIR="/opt/skol/wheels"
PYTHON_BIN="${PYTHON_BIN:-python3.14}"

VERSION="$("$PYTHON_BIN" - <<'PY'
import tomllib
with open("pyproject.toml", "rb") as f:
    print(tomllib.load(f)["project"]["version"])
PY
)"
echo "=== Building ${PACKAGE} ${VERSION} ==="

# Refuse to package uncommitted code: the .deb must match a commit.
if [ -n "$(git status --porcelain -- pypaperretriever pyproject.toml)" ]; then
    echo "ERROR: uncommitted changes under pypaperretriever/ or pyproject.toml." >&2
    exit 1
fi

rm -rf staging/ staging_scripts/
mkdir -p "staging${WHEEL_DIR}" staging_scripts deb_dist

echo "Building wheel..."
rm -f "dist/pypaperretriever-${VERSION}-"*.whl
"$PYTHON_BIN" -m build --wheel --outdir dist/
WHEEL="pypaperretriever-${VERSION}-py3-none-any.whl"
if [ ! -f "dist/${WHEEL}" ]; then
    echo "ERROR: expected dist/${WHEEL} after build." >&2
    exit 1
fi
cp "dist/${WHEEL}" "staging${WHEEL_DIR}/"

cat > staging_scripts/postinst <<EOF
#!/bin/sh
set -e
VENV=/opt/skol/venv
WHEEL=${WHEEL_DIR}/${WHEEL}
if [ -x "\${VENV}/bin/pip" ]; then
    echo "Installing \${WHEEL} into \${VENV}..."
    "\${VENV}/bin/pip" install --force-reinstall --no-deps --no-cache-dir "\${WHEEL}"
    # Pull in any dependency this version needs that the venv lacks.
    "\${VENV}/bin/pip" install --no-cache-dir "\${WHEEL}"
    if id skol >/dev/null 2>&1; then
        chown -R skol:skol "\${VENV}"
    fi
else
    echo "\${VENV} not found; skol's postinst will install \${WHEEL}."
fi
EOF
chmod 755 staging_scripts/postinst

DEB="deb_dist/${PACKAGE}_${VERSION}_all.deb"
rm -f "$DEB"
fpm -s dir -t deb \
    --name "$PACKAGE" \
    --version "$VERSION" \
    --license "MIT" \
    --description "pypaperretriever (piggyatbaqaqi fork) wheel for the skol virtualenv" \
    --maintainer "La Monte Henry Piggy Yarroll <piggy@piggy.com>" \
    --url "https://github.com/piggyatbaqaqi/pypaperretriever" \
    --category "python" \
    --architecture all \
    --no-auto-depends \
    --depends python3.14 \
    --deb-user root \
    --deb-group root \
    --after-install staging_scripts/postinst \
    --package "$DEB" \
    -C staging \
    .

rm -rf staging/ staging_scripts/

echo "=== Done ==="
ls -la "$DEB"
