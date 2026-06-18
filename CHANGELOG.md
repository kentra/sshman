# Changelog

## 0.1.0 — 2026-06-18

Initial release.

### Added

- TUI host list with table and card views (`v` to toggle)
- Add / edit / delete hosts via form
- SSH connection via Enter (uses `~/.ssh/id_rsa.pub` by default)
- CLI passthrough: `sshmen <args...>` forwards to `ssh`
- Filter hosts by name, hostname, IP, or tag (`/`)
- Jump host, SSH options, tags, and identity file support
- SQLite persistence via SQLAlchemy (`~/.sshmen/sshmen.db`)
- View mode preference persisted across sessions
