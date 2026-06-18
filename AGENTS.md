# sshmen

SSH TUI with host management.

## Stack

- **Python** >=3.12
- **Textual** — TUI framework
- **SQLAlchemy 2.0** — ORM backed by SQLite (`~/.sshmen/sshmen.db`)

## Project structure

```
sshmen/
├── pyproject.toml
├── sshmen/
│   ├── __init__.py
│   ├── __main__.py       # python -m sshmen
│   ├── app.py            # SSHMenuApp, main() (CLI passthrough or TUI)
│   ├── db.py             # engine, session factory, init_db, migration
│   ├── models.py         # Host, Setting ORM models
│   └── screens/
│       ├── __init__.py
│       ├── host_list.py  # HostListScreen, ConfirmDialog
│       └── host_form.py  # HostFormScreen (add/edit)
```

## Useful commands

```sh
source .venv/bin/activate
python -m sshmen            # start TUI
python -m sshmen <args...>  # pass args directly to ssh
sshmen                      # same (if installed via pip)
```

## Keybindings (host list)

| Key | Action |
|-----|--------|
| `a` | Add host |
| `e` | Edit host |
| `d` | Delete host |
| `Enter` | SSH connect |
| `v` | Toggle table/card view |
| `/` | Filter |
| `Escape` | Clear filter |
| `r` | Refresh |
| `q` | Quit |
