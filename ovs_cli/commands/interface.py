class InterfaceCommands:

    def do_interface(self, arg):
        """Select an interface for configuration."""

        if self.mode != "config":
            print("% Enter global configuration mode first.")
            return

        if not self.bridge:
            print("% No bridge selected. Use 'show bridges' and 'bridge <name>'.")
            return

        name = arg.strip()

        if not name:
            print("Usage: interface <name>")
            return

        try:
            interfaces = self.ovs.interfaces(self.bridge)
        except RuntimeError as e:
            print(f"% Error: {e}")
            return

        selected = next(
            (item for item in interfaces if item["name"] == name),
            None,
        )

        if selected is None:
            print(f"% Interface {name} does not exist on bridge {self.bridge}.")
            return

        if name == self.bridge or selected["type"] == "internal":
            print("% Cannot configure switchport settings on an internal interface.")
            return

        self.interface = name
        self.mode = "config-if"
        self.update_prompt()

    def _require_interface(self):
        if self.mode != "config-if" or not self.interface:
            print("% Select an interface first.")
            return False

        return True

    def do_description(self, arg):
        """Set interface description."""

        if not self._require_interface():
            return

        description = arg.strip()

        if not description:
            print("Usage: description <text>")
            return

        try:
            self.ovs.set_description(self.bridge, self.interface, description)
            print(f"% Description configured on {self.interface}.")
        except RuntimeError as e:
            print(f"% Error: {e}")

    def do_no(self, arg):
        """Negate a configuration command."""

        if not self._require_interface():
            return

        command = arg.strip()

        try:
            if command == "description":
                self.ovs.set_description(self.bridge, self.interface, "")
                print(f"% Description removed from {self.interface}.")
                return

            print(f"% Unsupported negated command: no {command}")

        except RuntimeError as e:
            print(f"% Error: {e}")

    def do_switchport(self, arg):
        """Configure switchport mode and VLANs."""

        if not self._require_interface():
            return

        parts = arg.split()

        try:
            if parts == ["mode", "access"]:
                self.ovs.set_access_vlan(self.bridge, self.interface, 1)
                print(f"% {self.interface} configured as access VLAN 1.")
                return

            if parts == ["mode", "trunk"]:
                self.ovs.set_trunk_vlans(self.bridge, self.interface)
                print(f"% {self.interface} configured as trunk.")
                return

            if len(parts) == 3 and parts[:2] == ["access", "vlan"]:
                vlan = self._parse_vlan(parts[2])
                self.ovs.set_access_vlan(self.bridge, self.interface, vlan)
                print(f"% Access VLAN {vlan} configured.")
                return

            if len(parts) >= 4 and parts[:3] == ["trunk", "allowed", "vlan"]:
                value = " ".join(parts[3:])

                if value == "all":
                    self.ovs.set_trunk_vlans(self.bridge, self.interface)
                    print("% All VLANs allowed.")
                    return

                vlans = self._parse_vlan_list(value)
                self.ovs.set_trunk_vlans(self.bridge, self.interface, vlans)
                print(f"% Allowed VLANs: {','.join(map(str, vlans))}")
                return

            print("% Invalid switchport command.")

        except (RuntimeError, ValueError) as e:
            print(f"% Error: {e}")

    def complete_interface(self, text, line, begidx, endidx):
        if self.mode != "config" or not self.bridge:
            return []

        try:
            interfaces = self.ovs.interfaces(self.bridge)
        except RuntimeError:
            return []

        names = [
            item["name"]
            for item in interfaces
            if item["name"] != self.bridge
            and item["type"] != "internal"
        ]

        return sorted(
            name for name in names
            if name.startswith(text)
        )

    def complete_switchport(self, text, line, begidx, endidx):
        if self.mode != "config-if" or not self.bridge:
            return []

        prefix = line[:begidx].strip().split()

        if prefix not in (
            ["switchport", "access", "vlan"],
            ["switchport", "trunk", "allowed", "vlan"],
        ):
            return []

        try:
            interfaces = self.ovs.interfaces(self.bridge)
        except RuntimeError:
            return []

        vlans = set()

        for item in interfaces:
            tag = item["tag"]

            if tag not in ("", "-"):
                vlans.add(tag)

            trunks = item["trunks"]

            if trunks not in ("", "-"):
                vlans.update(
                    vlan.strip()
                    for vlan in trunks.split(",")
                    if vlan.strip()
                )

        return sorted(
            (
                vlan for vlan in vlans
                if vlan.startswith(text)
            ),
            key=int,
        )

    @staticmethod
    def _parse_vlan(value):
        try:
            vlan = int(value)
        except ValueError:
            raise ValueError("VLAN must be an integer.")

        if not 1 <= vlan <= 4094:
            raise ValueError("VLAN must be between 1 and 4094.")

        return vlan

    def _parse_vlan_list(self, value):
        try:
            vlans = [
                self._parse_vlan(item.strip())
                for item in value.split(",")
            ]
        except ValueError:
            raise

        if not vlans:
            raise ValueError("VLAN list cannot be empty.")

        if len(vlans) != len(set(vlans)):
            raise ValueError("Duplicate VLANs are not allowed.")

        return sorted(vlans)
