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
        self.prompt = f"{self.hostname}# "

        self.ovs = OVS()
        self.bridge = None
        self.mode = "exec"
        self.interface = None

        bridges = self.ovs.bridges()

        if bridges:
            self.bridge = bridges[0]

    def emptyline(self):
        pass

    def default(self, line):
        print(f"% Unknown command: {line}")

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
