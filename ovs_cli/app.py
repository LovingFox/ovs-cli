import cmd
import socket

from .backend import OVS
from .commands.show import ShowCommands
from .commands.configure import ConfigureCommands
from .commands.interface import InterfaceCommands


class OVSCLI(
    ShowCommands,
    InterfaceCommands,
    ConfigureCommands,
    cmd.Cmd,
):
    intro = (
        "\nOpen vSwitch CLI\n"
        "Type 'help' or '?' for available commands.\n"
    )

    def __init__(self):
        super().__init__()

        self.hostname = socket.gethostname() or "ovs"
        self.ovs = OVS()

        bridges = self.ovs.bridges()

        self.bridge = bridges[0] if bridges else None
        self.mode = "exec"
        self.interface = None

        self.update_prompt()

    def update_prompt(self):
        bridge = self.bridge or "no-bridge"

        modes = {
            "exec": "",
            "config": "(config)",
            "config-if": "(config-if)",
        }

        mode = modes.get(self.mode, "")

        self.prompt = (
            f"{self.hostname}[{bridge}]{mode}# "
        )

    def emptyline(self):
        pass

    def default(self, line):
        print(f"% Unknown command: {line}")

    def do_bridge(self, arg):
        """Select an OVS bridge."""

        if self.mode != "exec":
            print("% Bridge selection is available only in EXEC mode.")
            return

        name = arg.strip()

        if not name:
            print("Usage: bridge <name>")
            return

        bridges = self.ovs.bridges()

        if name not in bridges:
            print(f"% Bridge {name} does not exist.")
            return

        if name == self.bridge:
            print(f"% Already using bridge {name}.")
            return

        self.bridge = name
        self.interface = None
        self.update_prompt()

        print(f"% Selected bridge {name}.")

    def do_quit(self, arg):
        """Exit CLI."""
        return True

    def do_write(self, arg):
        """Save OVS configuration."""

        if arg.strip() == "memory":
            print(
                "% OVSDB configuration is persistent "
                "and saved automatically."
            )
        else:
            print("Usage: write memory")

    def do_EOF(self, arg):
        print()
        return True
