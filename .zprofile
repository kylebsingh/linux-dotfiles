# ── Environment & PATH ──────────────────────────────────────
export BUN_INSTALL="$HOME/.bun"
typeset -U path
path=("$HOME/.local/bin" "$BUN_INSTALL/bin" $path)
