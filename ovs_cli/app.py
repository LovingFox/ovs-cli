import cmd
import readline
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

        readline.set_completer_delims(
            " \t\n`!@#$%^&*()=+[{]}\\|;'\",<>/?"
        )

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

    @staticmethod
    def _complete_prefix(text, candidates):
        matches = sorted({
            item for item in candidates
            if item.startswith(text)
        })

        return matches

    def completenames(self, text, *ignored):
        commands = super().completenames(text, *ignored)

        return self._complete_prefix(text, commands)

    def complete_bridge(self, text, line, begidx, endidx):
        if self.mode != "exec":
            return []

        try:
            bridges = self.ovs.bridges()
        except RuntimeError:
            return []

        return self._complete_prefix(text, bridges)

    def complete_show(self, text, line, begidx, endidx):
        parts = line[:begidx].strip().split()

        if parts == ["show", "bridge"]:
            try:
                bridges = self.ovs.bridges()
            except RuntimeError:
                return []

            return self._complete_prefix(text, bridges)

        if parts == ["show", "vlan"] and self.bridge:
            try:
                interfaces = self.ovs.interfaces(self.bridge)
            except RuntimeError:
                return []

            vlans = set()

            for item in interfaces:
                if item["tag"] != "-":
                    vlans.add(item["tag"])

                if item["trunks"] != "-":
                    vlans.update(
                        vlan.strip()
                        for vlan in item["trunks"].split(",")
                        if vlan.strip()
                    )

            return self._complete_prefix(
                text,
                sorted(vlans, key=int),
            )

        if (
            parts[:3] == ["show", "mac", "address-table"]
            and self.bridge
        ):
            filter_args = parts[3:]

            used_filters = set()

            for key, value in zip(
                filter_args[::2],
                filter_args[1::2],
            ):
                used_filters.add(key)

            # A filter key was entered, now complete its value.
            if len(filter_args) % 2:
                key = filter_args[-1]

                try:
                    entries = self.ovs.mac_table(self.bridge)
                except RuntimeError:
                    return []

                if key == "vlan":
                    candidates = {
                        str(item["vlan"])
                        for item in entries
                    }
                elif key == "port":
                    candidates = {
                        item["port"]
                        for item in entries
                    }
                elif key == "address":
                    candidates = {
                        item["mac"]
                        for item in entries
                    }
                else:
                    return []

                return self._complete_prefix(
                    text.lower(),
                    sorted(candidates),
                )

            # Otherwise, complete an available filter key.
            available = [
                key
                for key in ("vlan", "port", "address")
                if key not in used_filters
            ]

            return self._complete_prefix(text, available)

        commands = [
            "version",
            "bridge",
            "bridges",
            "interfaces",
            "interfaces status",
            "interfaces description",
            "vlan",
            "vlans",
            "mac",
            "mac address-table",
            "running-config",
        ]

        prefix = line[:begidx].strip()

        if prefix == "show":
            words = []
        elif prefix.startswith("show "):
            words = prefix[5:].split()
        else:
            return []

        matches = set()

        for command in commands:
            command_words = command.split()

            if command_words[:len(words)] != words:
                continue

            if len(command_words) <= len(words):
                continue

            next_word = command_words[len(words)]

            if next_word.startswith(text):
                matches.add(next_word)

        return sorted(matches)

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
