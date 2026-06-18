import re
import subprocess
from datetime import datetime
from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.screen import Screen
from rich.text import Text
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, ListItem, ListView, Static
from textual import work

from ..db import get_session
from ..models import Host, Setting


class PingResult(Message):
    def __init__(self, host_id: int, status: str) -> None:
        super().__init__()
        self.host_id = host_id
        self.status = status


class HostListScreen(Screen):
    BINDINGS = [
        Binding("a", "add_host", "Add"),
        Binding("e", "edit_host", "Edit"),
        Binding("d", "delete_host", "Delete"),
        Binding("v", "toggle_view", "Toggle View"),
        Binding("slash", "filter", "Filter", key_display="/"),
        Binding("escape", "clear_filter", "Clear Filter"),
        Binding("r", "refresh", "Refresh"),
        Binding("q", "app.quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.hosts: list[Host] = []
        self._all_hosts: list[Host] = []
        self._status: dict[int, str] = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Input(id="filter", placeholder="Search by name, hostname, IP, or tag...")
        with Horizontal(id="content"):
            yield DataTable(id="host-table", cursor_type="row")
            yield ListView(id="host-cards")
        yield Label(
            "No hosts configured. Press [bold]a[/bold] to add one.",
            id="empty-label",
        )
        yield Footer()

    def on_mount(self) -> None:
        self.load_hosts()
        self._load_view_mode()
        self._focus_visible_view()
        self._ping_all_hosts()
        self.set_interval(2, self._ping_all_hosts)

    def _focus_visible_view(self) -> None:
        table = self.query_one("#host-table")
        cards = self.query_one("#host-cards")
        if table.display:
            table.focus()
        elif cards.display:
            cards.focus()

    def _ping_all_hosts(self) -> None:
        for host in self.hosts:
            self._ping_worker(host)

    @work(thread=True)
    def _ping_worker(self, host: Host) -> None:
        try:
            result = subprocess.run(
                ["ping", "-c", "1", host.ip],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if result.returncode == 0:
                match = re.search(r"time=(\d+\.?\d*)\s*ms", result.stdout)
                if match:
                    status = f"Up({match.group(1)}ms)"
                else:
                    status = "Up"
            else:
                status = "Down"
        except (subprocess.TimeoutExpired, Exception):
            status = "Down"
        self.post_message(PingResult(host.id, status))

    def on_ping_result(self, event: PingResult) -> None:
        self._status[event.host_id] = event.status
        self._update_table()
        self._update_cards()

    def load_hosts(self) -> None:
        with get_session() as session:
            hosts = session.query(Host).order_by(Host.name).all()
        self._all_hosts = list(hosts)
        self.hosts = list(hosts)
        self._update_view()
        self._ping_all_hosts()

    def action_refresh(self) -> None:
        self.load_hosts()

    def _load_view_mode(self) -> None:
        with get_session() as session:
            setting = session.get(Setting, "view_mode")
        if setting is None:
            return
        self._set_view_mode(setting.value == "table")

    def _set_view_mode(self, show_table: bool) -> None:
        table = self.query_one("#host-table")
        cards = self.query_one("#host-cards")
        table.display = show_table
        cards.display = not show_table

    def _update_view(self) -> None:
        self._update_table()
        self._update_cards()
        self._update_empty_label()

    def _update_table(self) -> None:
        table = self.query_one("#host-table")
        cursor_row = table.cursor_row if table.cursor_row is not None else 0
        table.clear()
        table.add_columns("Name", "Hostname", "IP", "Port", "Username", "Tags", "Status")
        for host in self.hosts:
            status = self._status.get(host.id, "")
            if status.startswith("Up"):
                status_text = Text(status, style="green")
            elif status == "Down":
                status_text = Text(status, style="red")
            else:
                status_text = Text(status)
            table.add_row(
                host.name,
                host.hostname or "",
                host.ip,
                str(host.port),
                host.username,
                ", ".join(host.tags or []),
                status_text,
            )
        if self.hosts:
            row = min(cursor_row, len(self.hosts) - 1)
            table.move_cursor(row=row, column=0)

    def _update_cards(self) -> None:
        cards = self.query_one("#host-cards")
        cards.clear()
        for host in self.hosts:
            note = (host.notes[:80] + "...") if host.notes and len(host.notes) > 80 else (host.notes or "")
            tags = ", ".join(host.tags) if host.tags else ""
            options = ", ".join(host.ssh_options) if host.ssh_options else ""
            status = self._status.get(host.id, "")
            if status.startswith("Up"):
                status_str = f"[green]{status}[/green]"
            elif status == "Down":
                status_str = f"[red]{status}[/red]"
            else:
                status_str = status

            host_str = host.hostname if host.hostname else host.ip
            card = Vertical(
                Static(f"[bold]{host.name}[/bold]"),
                Static(f"{host.username}@{host_str}:{host.port}"),
                Static(f"IP: {host.ip}"),
                Static(f"Status: {status_str}"),
                Static(f"Identity: {host.identity_file or '-'}"),
                Static(f"Jump: {host.jump_host or '-'}"),
                Static(f"Options: {options or '-'}"),
                Static(f"[accent]{tags}[/accent]" if tags else ""),
                Static(f"Notes: {note or '-'}"),
                classes="host-card",
            )
            cards.append(ListItem(card))

        if self.hosts:
            cards.index = 0

    def _update_empty_label(self) -> None:
        label = self.query_one("#empty-label")
        label.display = len(self.hosts) == 0

    def _get_selected_host(self) -> Optional[Host]:
        table = self.query_one("#host-table")
        if table.display and table.cursor_row is not None:
            idx = table.cursor_row
            if 0 <= idx < len(self.hosts):
                return self.hosts[idx]

        cards = self.query_one("#host-cards")
        if cards.display and cards.index is not None:
            idx = cards.index
            if 0 <= idx < len(self.hosts):
                return self.hosts[idx]

        return None

    def action_connect(self) -> None:
        host = self._get_selected_host()
        if host is None:
            self.notify("No host selected", severity="warning")
            return

        cmd = self._build_ssh_cmd(host)

        with self.app.suspend():
            subprocess.run(cmd, check=False)

        with get_session() as session:
            db_host = session.get(Host, host.id)
            if db_host:
                db_host.updated_at = datetime.now()
                session.commit()

        self.load_hosts()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        self.action_connect()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self.action_connect()

    def _build_ssh_cmd(self, host: Host) -> list[str]:
        cmd = ["ssh"]
        if host.port and host.port != 22:
            cmd.extend(["-p", str(host.port)])
        if host.identity_file:
            cmd.extend(["-i", host.identity_file])
        if host.jump_host:
            cmd.extend(["-J", host.jump_host])
        if host.ssh_options:
            for opt in host.ssh_options:
                cmd.extend(["-o", opt])
        cmd.append(f"{host.username}@{host.ip}")
        return cmd

    def action_add_host(self) -> None:
        from .host_form import HostFormScreen

        self.app.push_screen(HostFormScreen(), self._on_form_dismissed)

    def action_edit_host(self) -> None:
        host = self._get_selected_host()
        if host is None:
            self.notify("No host selected", severity="warning")
            return
        from .host_form import HostFormScreen

        self.app.push_screen(HostFormScreen(host=host), self._on_form_dismissed)

    def action_delete_host(self) -> None:
        host = self._get_selected_host()
        if host is None:
            self.notify("No host selected", severity="warning")
            return
        self.app.push_screen(
            ConfirmDialog(f"Delete host '{host.name}'?"),
            self._on_delete_confirmed,
        )

    def _on_delete_confirmed(self, confirmed: bool) -> None:
        if not confirmed:
            return
        host = self._get_selected_host()
        if host is None:
            return
        with get_session() as session:
            db_host = session.get(Host, host.id)
            if db_host:
                session.delete(db_host)
                session.commit()
        self.load_hosts()

    def _on_form_dismissed(self, result: object) -> None:
        if result:
            self.load_hosts()

    def action_toggle_view(self) -> None:
        table = self.query_one("#host-table")
        cards = self.query_one("#host-cards")
        is_table = table.display
        self._set_view_mode(not is_table)

        new_mode = "card" if is_table else "table"
        with get_session() as session:
            setting = session.get(Setting, "view_mode")
            if setting is None:
                setting = Setting(key="view_mode")
                session.add(setting)
            setting.value = new_mode
            session.commit()

    def action_filter(self) -> None:
        filter_input = self.query_one("#filter")
        filter_input.display = True
        filter_input.focus()

    def action_clear_filter(self) -> None:
        filter_input = self.query_one("#filter")
        filter_input.value = ""
        filter_input.display = False
        self.hosts = list(self._all_hosts)
        self._update_view()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "filter":
            self._apply_filter(event.value)

    def _apply_filter(self, query: str) -> None:
        if not query:
            self.hosts = list(self._all_hosts)
        else:
            q = query.lower()
            self.hosts = [
                h
                for h in self._all_hosts
                if q in h.name.lower()
                or (h.hostname and q in h.hostname.lower())
                or q in h.ip.lower()
                or any(q in (t or "").lower() for t in (h.tags or []))
            ]
        self._update_view()


class ConfirmDialog(Screen):
    BINDINGS = [
        Binding("escape", "no", "No"),
        Binding("enter", "yes", "Yes"),
    ]

    def __init__(self, message: str):
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        with Vertical(classes="confirm-dialog"):
            yield Label(self.message, id="confirm-message")
            with Horizontal(classes="confirm-buttons"):
                yield Button("No", variant="default", id="no")
                yield Button("Yes", variant="primary", id="yes")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")

    def action_yes(self) -> None:
        self.dismiss(True)

    def action_no(self) -> None:
        self.dismiss(False)
