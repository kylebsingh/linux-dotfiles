#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/kylebsingh/linux-dotfiles.git"
DEFAULT_DIR="$HOME/Workspace/linux-dotfiles"
BACKUP_ROOT="$HOME/.dotfiles-backup/$(date +%Y%m%d-%H%M%S)"
BACKUP_CREATED=false

AUTO_YES=false
NO_GUI=false
SKIP_PACKAGES=false
DESKTOP_MODE="auto" # auto | force | skip
GIT_NAME=""
GIT_EMAIL=""

usage() {
  cat <<'EOF'
Usage: bootstrap.sh [options]

Options:
  --yes               Run non-interactively (accept defaults)
  --no-gui            Skip GUI packages (Ghostty, Nerd Font) and desktop configs
  --skip-packages     Skip package installation (only link dotfiles)
  --with-desktop      Force-link Umbriel/Noctalia configs even if not installed
  --no-desktop        Never link Umbriel/Noctalia configs
  --name <name>       Set git user.name if not already configured
  --email <email>     Set git user.email if not already configured
  -h, --help          Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --yes|-y) AUTO_YES=true; shift ;;
    --no-gui) NO_GUI=true; DESKTOP_MODE="skip"; shift ;;
    --skip-packages) SKIP_PACKAGES=true; shift ;;
    --with-desktop) DESKTOP_MODE="force"; shift ;;
    --no-desktop) DESKTOP_MODE="skip"; shift ;;
    --name) GIT_NAME="${2:?--name requires a value}"; shift 2 ;;
    --email) GIT_EMAIL="${2:?--email requires a value}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
done

log() { printf '\033[1;33m==>\033[0m %s\n' "$*"; }
info() { printf '    %s\n' "$*"; }
warn() { printf '\033[1;31m!\033[0m   %s\n' "$*" >&2; }

confirm() {
  local prompt="$1"
  if $AUTO_YES; then
    return 0
  fi
  local reply
  read -r -p "$prompt [Y/n] " reply
  [[ -z "$reply" || "$reply" =~ ^[Yy]$ ]]
}

# Resolve repo directory: use local checkout if running from inside it, otherwise clone.
resolve_repo() {
  local script_dir=""
  if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
    script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  fi

  if [[ -n "$script_dir" && -f "$script_dir/.zshrc" && -d "$script_dir/.config" ]]; then
    DOTFILES_DIR="$script_dir"
    log "Using local dotfiles checkout: $DOTFILES_DIR"
    return
  fi

  DOTFILES_DIR="$DEFAULT_DIR"
  if [[ -d "$DOTFILES_DIR/.git" ]]; then
    log "Updating existing checkout at $DOTFILES_DIR"
    git -C "$DOTFILES_DIR" pull --ff-only || warn "Could not fast-forward $DOTFILES_DIR; continuing with local files."
  else
    log "Cloning $REPO_URL into $DOTFILES_DIR"
    mkdir -p "$(dirname "$DOTFILES_DIR")"
    git clone "$REPO_URL" "$DOTFILES_DIR"
  fi
}

install_packages() {
  if $SKIP_PACKAGES; then
    log "Skipping package installation (--skip-packages)"
    return
  fi

  if command -v pacman >/dev/null 2>&1; then
    local pkgs=(
      zsh git github-cli fzf zoxide eza bat ripgrep fd fastfetch starship
      zsh-autosuggestions zsh-completions zsh-history-substring-search zsh-syntax-highlighting pkgfile
    )
    if ! $NO_GUI; then
      pkgs+=(ghostty ttf-meslo-nerd)
    fi
    log "Installing packages via pacman"
    sudo pacman -S --needed --noconfirm "${pkgs[@]}"
  elif command -v dnf >/dev/null 2>&1; then
    local pkgs=(zsh git gh fzf zoxide bat ripgrep fd-find fastfetch zsh-autosuggestions zsh-syntax-highlighting)
    log "Installing packages via dnf"
    sudo dnf install -y "${pkgs[@]}"
    command -v starship >/dev/null 2>&1 || curl -sS https://starship.rs/install.sh | sh -s -- -y
  elif command -v apt-get >/dev/null 2>&1; then
    local pkgs=(zsh git gh fzf zoxide bat ripgrep fd-find zsh-autosuggestions zsh-syntax-highlighting)
    log "Installing packages via apt"
    sudo apt-get update && sudo apt-get install -y "${pkgs[@]}"
    command -v starship >/dev/null 2>&1 || curl -sS https://starship.rs/install.sh | sh -s -- -y
  else
    warn "Unsupported package manager; install zsh, fzf, zoxide, eza, bat, starship, fastfetch manually."
  fi
}

link_file() {
  local rel="$1"
  local src="$DOTFILES_DIR/$rel"
  local dst="$HOME/$rel"

  if [[ ! -e "$src" ]]; then
    warn "Missing source file: $src"
    return
  fi

  mkdir -p "$(dirname "$dst")"

  if [[ -L "$dst" && "$(readlink -f "$dst")" == "$(readlink -f "$src")" ]]; then
    info "ok    ~/$rel"
    return
  fi

  if [[ -e "$dst" || -L "$dst" ]]; then
    mkdir -p "$BACKUP_ROOT/$(dirname "$rel")"
    mv "$dst" "$BACKUP_ROOT/$rel"
    BACKUP_CREATED=true
    info "bak   ~/$rel -> $BACKUP_ROOT/$rel"
  fi

  ln -s "$src" "$dst"
  info "link  ~/$rel"
}

link_configs() {
  log "Linking core shell & terminal configs"
  local core_files=(
    ".zshrc"
    ".zprofile"
    ".config/starship.toml"
    ".config/fastfetch/config.jsonc"
  )
  if ! $NO_GUI; then
    core_files+=(
      ".config/ghostty/config.ghostty"
      ".config/ghostty/themes/flynt-dark"
      ".config/ghostty/themes/flynt-light"
    )
  fi

  for f in "${core_files[@]}"; do
    link_file "$f"
  done

  # Conditionally link Umbriel/Noctalia desktop configs only if installed (or forced)
  local should_link_desktop=false
  case "$DESKTOP_MODE" in
    force) should_link_desktop=true ;;
    skip) should_link_desktop=false ;;
    auto)
      if command -v umbriel >/dev/null 2>&1 || command -v noctalia >/dev/null 2>&1; then
        should_link_desktop=true
      fi
      ;;
  esac

  if $should_link_desktop; then
    log "Linking Umbriel / Noctalia desktop configs"
    local desktop_files=(
      ".config/umbriel/config.toml"
      ".config/umbriel/noctalia.toml"
      ".config/umbriel/hold-quit"
      ".config/umbriel/hold_quit_overlay.py"
      ".config/umbriel/super-emoji"
    )
    for f in "${desktop_files[@]}"; do
      link_file "$f"
    done
  else
    log "Skipping Umbriel / Noctalia configs (not installed; pass --with-desktop to force)"
  fi
}

configure_git() {
  local current_name current_email
  current_name="$(git config --global --get user.name || true)"
  current_email="$(git config --global --get user.email || true)"

  if [[ -z "$current_name" ]]; then
    if [[ -z "$GIT_NAME" ]] && ! $AUTO_YES; then
      read -r -p "Git user.name (leave blank to skip): " GIT_NAME
    fi
    [[ -n "$GIT_NAME" ]] && git config --global user.name "$GIT_NAME"
  fi

  if [[ -z "$current_email" ]]; then
    if [[ -z "$GIT_EMAIL" ]] && ! $AUTO_YES; then
      read -r -p "Git user.email (leave blank to skip): " GIT_EMAIL
    fi
    [[ -n "$GIT_EMAIL" ]] && git config --global user.email "$GIT_EMAIL"
  fi
}

configure_shell() {
  local zsh_path
  zsh_path="$(command -v zsh || true)"
  [[ -z "$zsh_path" ]] && return

  local current_shell
  current_shell="$(getent passwd "$USER" | cut -d: -f7 || echo "${SHELL:-}")"
  if [[ "$current_shell" == "$zsh_path" ]]; then
    return
  fi

  if confirm "Change default login shell to $zsh_path?"; then
    chsh -s "$zsh_path" || warn "Could not change shell automatically; run: chsh -s $zsh_path"
  fi
}

main() {
  install_packages
  resolve_repo
  link_configs
  configure_git
  configure_shell

  echo ""
  log "Done!"
  if $BACKUP_CREATED; then
    info "Previous files backed up to: $BACKUP_ROOT"
  fi
  info "Restart your terminal (or run 'exec zsh') to apply changes."
}

main "$@"
