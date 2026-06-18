import subprocess
import sys

from textual.app import App

from .db import get_session, init_db
from .models import Setting
from .screens.host_list import HostListScreen


class SSHMenuApp(App):
    CSS = """
    Screen {
        background: $surface;
    }

    #filter {
        dock: top;
        margin: 0 1;
        display: none;
    }

    #host-table {
        height: 1fr;
        margin: 0 1;
    }

    #host-cards {
        height: 1fr;
        margin: 0 1;
    }

    #empty-label {
        height: 1fr;
        content-align: center middle;
        color: $text-muted;
    }

    .host-card {
        border: solid $primary;
        margin: 0 0 1 0;
        padding: 0 1;
    }

    .confirm-dialog {
        width: 40;
        height: 8;
        border: thick $primary;
        background: $surface;
        align: center middle;
    }

    #confirm-message {
        text-align: center;
        margin: 1;
    }

    .confirm-buttons {
        align: center middle;
        height: 3;
    }

    #form-title {
        text-style: bold;
        padding: 1;
        content-align: center middle;
        width: 100%;
    }

    .form-buttons {
        align: center middle;
        height: 3;
        margin: 1 0;
    }

    Button {
        margin: 1 1;
    }
    """

    def on_mount(self) -> None:
        init_db()
        with get_session() as session:
            saved = session.get(Setting, "theme")
        if saved and saved.value:
            self.theme = saved.value
        self.push_screen(HostListScreen())

    def watch_theme(self, old_theme: str, new_theme: str) -> None:
        with get_session() as session:
            setting = session.get(Setting, "theme")
            if setting is None:
                setting = Setting(key="theme")
                session.add(setting)
            setting.value = new_theme
            session.commit()


def main():
    args = sys.argv[1:]
    if args:
        subprocess.run(["ssh", *args])
    else:
        app = SSHMenuApp()
        app.run()
