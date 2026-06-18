from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Input, Label, TextArea

from ..db import get_session
from ..models import Host


class HostFormScreen(Screen):
    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(self, host: Optional[Host] = None):
        super().__init__()
        self.host = host
        self.edit_mode = host is not None

    def compose(self) -> ComposeResult:
        title = "[bold]Edit Host[/bold]" if self.edit_mode else "[bold]Add Host[/bold]"
        with VerticalScroll():
            yield Label(title, id="form-title")
            yield Label("Name *")
            yield Input(id="f-name", placeholder="Display name")
            yield Label("Hostname (DNS)")
            yield Input(id="f-hostname", placeholder="server.example.com (optional)")
            yield Label("IP Address *")
            yield Input(id="f-ip", placeholder="192.168.1.100")
            yield Label("Port")
            yield Input(id="f-port", placeholder="22")
            yield Label("Username")
            yield Input(id="f-username", placeholder="root")
            yield Label("Identity File")
            yield Input(id="f-identity-file", placeholder="~/.ssh/id_rsa.pub", value="~/.ssh/id_rsa.pub")
            yield Label("Jump Host")
            yield Input(id="f-jump-host", placeholder="user@host:port (optional)")
            yield Label("SSH Options")
            yield TextArea(
                id="f-ssh-options",
                placeholder="One -o Key=Value per line (optional)",
            )
            yield Label("Tags")
            yield Input(id="f-tags", placeholder="comma, separated, tags (optional)")
            yield Label("Notes")
            yield TextArea(id="f-notes", placeholder="Any notes about this host")
            with Horizontal(classes="form-buttons"):
                yield Button("Cancel", variant="default", id="f-cancel")
                yield Button("Save", variant="primary", id="f-save")

    def on_mount(self) -> None:
        if self.edit_mode and self.host:
            self._populate_fields()

    def _populate_fields(self) -> None:
        host = self.host
        self.query_one("#f-name", Input).value = host.name or ""
        self.query_one("#f-hostname", Input).value = host.hostname or ""
        self.query_one("#f-ip", Input).value = host.ip or ""
        self.query_one("#f-port", Input).value = str(host.port or 22)
        self.query_one("#f-username", Input).value = host.username or ""
        self.query_one("#f-identity-file", Input).value = host.identity_file or ""
        self.query_one("#f-jump-host", Input).value = host.jump_host or ""
        if host.ssh_options:
            self.query_one("#f-ssh-options", TextArea).text = "\n".join(host.ssh_options)
        if host.tags:
            self.query_one("#f-tags", Input).value = ", ".join(host.tags)
        self.query_one("#f-notes", TextArea).text = host.notes or ""

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "f-save":
            self._save_host()
        elif event.button.id == "f-cancel":
            self.dismiss(None)

    def action_cancel(self) -> None:
        self.dismiss(None)

    def _save_host(self) -> None:
        name = self.query_one("#f-name", Input).value.strip()
        hostname = self.query_one("#f-hostname", Input).value.strip() or None
        ip = self.query_one("#f-ip", Input).value.strip()

        if not name:
            self.notify("Name is required", severity="error")
            self.query_one("#f-name", Input).focus()
            return
        if not ip:
            self.notify("IP Address is required", severity="error")
            self.query_one("#f-ip", Input).focus()
            return

        port_str = self.query_one("#f-port", Input).value.strip()
        try:
            port = int(port_str) if port_str else 22
        except ValueError:
            self.notify("Port must be a number", severity="error")
            self.query_one("#f-port", Input).focus()
            return

        username = self.query_one("#f-username", Input).value.strip() or "root"
        identity_file = self.query_one("#f-identity-file", Input).value.strip() or None
        jump_host = self.query_one("#f-jump-host", Input).value.strip() or None

        options_str = self.query_one("#f-ssh-options", TextArea).text.strip()
        ssh_options = (
            [l.strip() for l in options_str.split("\n") if l.strip()]
            if options_str
            else None
        )

        tags_str = self.query_one("#f-tags", Input).value.strip()
        tags = (
            [t.strip() for t in tags_str.split(",") if t.strip()]
            if tags_str
            else None
        )

        notes = self.query_one("#f-notes", TextArea).text.strip() or None

        with get_session() as session:
            if self.edit_mode and self.host:
                db_host = session.get(Host, self.host.id)
                if db_host is None:
                    self.notify("Host not found in database", severity="error")
                    return
                db_host.name = name
                db_host.hostname = hostname
                db_host.ip = ip
                db_host.port = port
                db_host.username = username
                db_host.identity_file = identity_file
                db_host.jump_host = jump_host
                db_host.ssh_options = ssh_options
                db_host.tags = tags
                db_host.notes = notes
            else:
                db_host = Host(
                    name=name,
                    hostname=hostname,
                    ip=ip,
                    port=port,
                    username=username,
                    identity_file=identity_file,
                    jump_host=jump_host,
                    ssh_options=ssh_options,
                    tags=tags,
                    notes=notes,
                )
                session.add(db_host)
            session.commit()

        self.dismiss(True)
