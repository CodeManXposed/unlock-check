#!/bin/sh
# Download a pinned revision, verify the Python file and remove it after use.
unlock_check_main() (
    set -eu
    umask 077
    for tool in curl python3 mktemp; do
        if ! command -v "$tool" >/dev/null 2>&1; then
            echo "缺少 $tool。请先安装 curl、Python 3.8+ 和 mktemp。" >&2
            exit 1
        fi
    done
    python3 -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else "需要 Python 3.8 或更新版本")'
    revision=cad494c5f5fa5da3ff942a29c82bff272beb3ee6
    digest=6f68bcd361a3d27bb3647671a8ab02625043e9a3f727093fd394aeb50dc2ecf2
    script=$(mktemp "${TMPDIR:-/tmp}/unlock-check.XXXXXXXX")
    trap 'rm -f -- "$script"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    trap 'exit 129' HUP
    curl -q -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 8 \
        --max-time 30 --retry 2 --max-filesize 1048576 \
        "https://raw.githubusercontent.com/CodeManXposed/unlock-check/$revision/unlock.py" \
        -o "$script"
    python3 -I -c '
import hashlib, pathlib, sys
if hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest() != sys.argv[2]:
    sys.exit("SHA-256 校验失败，已停止运行。")
' "$script" "$digest"
    python3 -I "$script" "$@" </dev/null
)
unlock_check_main "$@"
