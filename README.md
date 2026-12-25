# linux-dotfiles

Personal shell, terminal, and desktop configuration files (CachyOS / Arch Linux) styled with the [Flynt](https://flynt-theme.github.io/flynt/) palette.

## What's included

- **Zsh** (`.zshrc`, `.zprofile`) — native completion, `zinit` + `fzf-tab` (Flynt Dark vertical menu with `eza` previews), `zoxide` (`cd`), `eza` (`ls`/`ll`/`la`/`lt`), `bat` (`cat`), `zsh-autosuggestions`, `zsh-syntax-highlighting`, `zsh-history-substring-search`, and an `open` helper for Nautilus.
- **Starship** (`.config/starship.toml`) — two-line Split Horizon prompt in Flynt Dark with Nerd Font icons.
- **Ghostty** (`.config/ghostty/`) — Flynt Dark & Light themes, `MesloLGS Nerd Font`, balanced padding.
- **Fastfetch** (`.config/fastfetch/config.jsonc`) — minimal system summary.
- **Umbriel / Noctalia** (`.config/umbriel/`) — Wayland compositor config & helper scripts, **only linked if `umbriel` or `noctalia` is installed** (or when `--with-desktop` is passed).

## One-command install

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/kylebsingh/linux-dotfiles/main/bootstrap.sh)
```

Read [`bootstrap.sh`](bootstrap.sh) before running it. It is safe to re-run and:

1. **Backs up** any existing config it replaces to `~/.dotfiles-backup/<timestamp>/` (nothing is deleted).
2. **Installs tools** via `pacman` (Arch/CachyOS), `dnf` (Fedora), or `apt` (Ubuntu/Debian).
3. **Clones** this repo to `~/Workspace/linux-dotfiles` and symlinks the shell/terminal configs.
4. **Conditionally links** `.config/umbriel/` only if `umbriel` or `noctalia` is installed on the machine.
5. **Prompts** for Git `user.name` / `user.email` if not already set (never committed to this repo) and switches your login shell to `zsh`.

### Options

```bash
./bootstrap.sh --yes             # Non-interactive
./bootstrap.sh --skip-packages   # Link dotfiles only (no package install)
./bootstrap.sh --no-gui          # Server / headless mode (skip Ghostty & desktop)
./bootstrap.sh --with-desktop    # Force-link Umbriel/Noctalia configs
./bootstrap.sh --no-desktop      # Skip Umbriel/Noctalia configs
```

## Manual install with GNU Stow

```bash
git clone https://github.com/kylebsingh/linux-dotfiles.git ~/Workspace/linux-dotfiles
cd ~/Workspace/linux-dotfiles
stow .
```

*(Note: `stow .` links everything, including `.config/umbriel/`.)*

## License

[MIT](LICENSE)
