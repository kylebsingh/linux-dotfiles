# ── Environment & PATH ──────────────────────────────────────
export BUN_INSTALL="$HOME/.bun"
typeset -U path
path=("$HOME/.local/bin" "$BUN_INSTALL/bin" $path)

# Flynt 2.0 Dark colors for fzf & fzf-tab
export FZF_DEFAULT_OPTS=" \
  --height=40% --layout=reverse --border=rounded --margin=0,1 \
  --color=bg+:#26231F,bg:#100E0C,spinner:#D59C3A,hl:#D57F4D \
  --color=fg:#D8CEBC,header:#887768,info:#A89A88,pointer:#D59C3A \
  --color=marker:#9EA651,fg+:#F5EDD8,prompt:#D59C3A,hl+:#E3B060 \
  --color=border:#322F2B,gutter:#100E0C"

# ── Shell Options & History ─────────────────────────────────
HISTFILE="$HOME/.zsh_history"
HISTSIZE=50000
SAVEHIST=50000

setopt AUTO_CD
setopt HIST_IGNORE_DUPS HIST_IGNORE_SPACE SHARE_HISTORY APPEND_HISTORY
setopt INTERACTIVE_COMMENTS

# ── Completion ──────────────────────────────────────────────
ZSH_CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/zsh"
[[ -d "$ZSH_CACHE_DIR" ]] || mkdir -p "$ZSH_CACHE_DIR"

autoload -Uz compinit && compinit -d "$ZSH_CACHE_DIR/zcompdump"
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'
zstyle ':completion:*' menu no
zstyle ':completion:*:descriptions' format '[%d]'

# ── Plugin Manager (Zinit) ──────────────────────────────────
ZINIT_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/zinit/zinit.git"
if [[ ! -f "$ZINIT_HOME/zinit.zsh" ]]; then
    mkdir -p "$(dirname "$ZINIT_HOME")" && chmod g-rwX "$(dirname "$ZINIT_HOME")"
    git clone https://github.com/zdharma-continuum/zinit "$ZINIT_HOME"
fi

source "$ZINIT_HOME/zinit.zsh"
autoload -Uz _zinit
(( ${+_comps} )) && _comps[zinit]=_zinit

zinit light-mode for \
    zdharma-continuum/zinit-annex-as-monitor \
    zdharma-continuum/zinit-annex-bin-gem-node \
    zdharma-continuum/zinit-annex-patch-dl \
    zdharma-continuum/zinit-annex-rust

# ── Functions ───────────────────────────────────────────────
open() {
    local target="${1:-.}"
    if [[ ! -e "$target" ]]; then
        print -u2 "open: no such file or directory: $target"
        return 1
    fi
    if [[ -d "$target" ]]; then
        (nautilus --new-window "$target" >/dev/null 2>&1 &)
    else
        (nautilus --new-window --select "$target" >/dev/null 2>&1 &)
    fi
}

# ── Aliases ─────────────────────────────────────────────────
if command -v eza >/dev/null; then
    alias ls='eza --icons=auto --group-directories-first'
    alias ll='eza -lh --icons=auto --git --group-directories-first'
    alias la='eza -lah --icons=auto --git --group-directories-first'
    alias lt='eza --tree --level=2 --icons=auto'
fi
command -v bat >/dev/null && alias cat='bat --paging=never'
alias c='clear'
alias update='sudo pacman -Syu'

# ── Tools & Prompt ──────────────────────────────────────────
command -v fzf >/dev/null && source <(fzf --zsh)
command -v zoxide >/dev/null && eval "$(zoxide init zsh --cmd cd)"
command -v starship >/dev/null && eval "$(starship init zsh)"

# ── Plugins ─────────────────────────────────────────────────
# fzf-tab must load after compinit & fzf --zsh, and before autosuggestions/syntax-highlighting
zinit light Aloxaf/fzf-tab
zstyle ':fzf-tab:*' use-fzf-default-opts yes
zstyle ':fzf-tab:complete:cd:*' fzf-preview 'eza -1 --color=always --icons=always -- $realpath'
zstyle ':fzf-tab:complete:__zoxide_z:*' fzf-preview 'eza -1 --color=always --icons=always -- $realpath'

[[ -r /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh ]] && \
    source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
[[ -r /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]] && \
    source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
[[ -r /usr/share/zsh/plugins/zsh-history-substring-search/zsh-history-substring-search.zsh ]] && {
    source /usr/share/zsh/plugins/zsh-history-substring-search/zsh-history-substring-search.zsh
    bindkey '^[[A' history-substring-search-up
    bindkey '^[[B' history-substring-search-down
}
[[ -r /usr/share/doc/pkgfile/command-not-found.zsh ]] && \
    source /usr/share/doc/pkgfile/command-not-found.zsh

# ── Greeting ────────────────────────────────────────────────
command -v fastfetch >/dev/null && fastfetch
