#!/usr/bin/env sh
# vibeml installer for Linux and macOS.
#
#   curl -fsSL https://github.com/vishnusureshperumbavoor/vibeml/releases/latest/download/install.sh | sh
#
# Environment:
#   VIBEML_VERSION      pinned version (default: 0.1.10), or "latest"
#   VIBEML_GIT_REF      GitHub tag/branch fallback (default: v<version>)
#   VIBEML_REPO         GitHub repo used for the source fallback
#   VIBEML_ENGINE_REF   vsptrainagents git ref for the pre-PyPI fallback
#                       (default: v1.1.1; ignored once PyPI has both)
set -eu

REPO="${VIBEML_REPO:-vishnusureshperumbavoor/vibeml}"
VERSION="${VIBEML_VERSION:-0.1.10}"
GIT_REF="${VIBEML_GIT_REF:-v${VERSION}}"
if [ "$VERSION" = "latest" ]; then
    GIT_REF="${VIBEML_GIT_REF:-master}"
fi

usage() {
    cat <<'EOF'
Usage: install.sh [--uninstall]

Installs the vibeml SDK/CLI with uv, without root privileges.
Set VIBEML_VERSION to pin a release, e.g. VIBEML_VERSION=0.1.10.
EOF
}

uninstall() {
    if command -v uv >/dev/null 2>&1; then
        uv tool uninstall vibeml-studio || true
        printf "vibeml-studio removed\n"
    else
        printf "uv is not installed; nothing to uninstall.\n" >&2
    fi
}

if [ "${1:-}" = "--uninstall" ]; then
    uninstall
    exit 0
fi
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

case "$(uname -s)" in
    Linux|Darwin) ;;
    *)
        printf "vibeml currently supports Linux and macOS only.\n" >&2
        exit 1
        ;;
esac

if ! command -v uv >/dev/null 2>&1; then
    printf "uv not found; installing it from astral.sh ...\n"
    if ! command -v curl >/dev/null 2>&1; then
        printf "curl is required to bootstrap uv.\n" >&2
        exit 1
    fi
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi

install_pypi() {
    uv tool install --force --quiet "$PACKAGE"
}

install_github() {
    # vibeml-studio depends on vsptrainagents; until both are on PyPI the
    # engine is supplied straight from its Git tag (same fallback shape as
    # vspagent 4.0.0's GitHub install).
    uv tool install --force --quiet \
        --with "vsptrainagents[jarvis] @ git+https://github.com/vishnusureshperumbavoor/vsptrainagent.git@${VIBEML_ENGINE_REF:-v1.1.1}" \
        "vibeml-studio @ git+https://github.com/${REPO}.git@${1}"
}

pypi_has_version() {
    command -v curl >/dev/null 2>&1 || return 1
    curl -fsS -o /dev/null "https://pypi.org/pypi/vibeml-studio/${VERSION}/json" 2>/dev/null
}

if [ "$VERSION" = "latest" ]; then
    printf "Installing vibeml-studio from GitHub (%s) ...\n" "$GIT_REF"
    install_github "$GIT_REF"
else
    PACKAGE="vibeml-studio[jarvis]==${VERSION}"
    if pypi_has_version; then
        printf "Installing %s from PyPI ...\n" "$PACKAGE"
        if ! install_pypi; then
            printf "PyPI install failed; using GitHub (%s) ...\n" "$GIT_REF"
            install_github "$GIT_REF" || install_github master
        fi
    else
        printf "Installing %s from GitHub (%s) ...\n" "$PACKAGE" "$GIT_REF"
        if ! install_github "$GIT_REF"; then
            printf "Tag %s not found; using master ...\n" "$GIT_REF"
            install_github master
        fi
    fi
fi

ACTUAL_BIN="$(uv tool dir --bin 2>/dev/null || printf '%s' "$HOME/.local/bin")"
INSTALLED_VERSION="$("$ACTUAL_BIN/vibeml" --version 2>/dev/null | awk '{print $NF}' || true)"
[ -n "$INSTALLED_VERSION" ] || INSTALLED_VERSION="$VERSION"

printf "\nvibeml %s installed successfully\n" "$INSTALLED_VERSION"
printf "  binary   %s/vibeml\n" "$ACTUAL_BIN"
printf "  alias    %s/vibeml-studio\n" "$ACTUAL_BIN"
printf "\nGet started\n"
printf "  vibeml dataset audit -i data.jsonl\n"
printf "  vibeml train --dataset train.jsonl --eval-dataset eval.jsonl --plan\n"
printf "  vibeml studio\n"
printf "docs      https://github.com/%s\n" "$REPO"

if ! printf '%s' "$PATH" | tr ':' '\n' | grep -qx "$ACTUAL_BIN"; then
    printf "\nAdd %s to PATH:\n" "$ACTUAL_BIN"
    printf "  export PATH=\"%s:\$PATH\"\n" "$ACTUAL_BIN"
fi
