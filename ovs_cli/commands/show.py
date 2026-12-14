import shlex


class ShowCommands:

    def do_show(self, arg):
        """Show system information."""

        try:
            args = shlex.split(arg)

            if not args:
                print("Usage: show <command>")
                return

            command = " ".join(args)

            commands = {
                "version": self.show_version,
                "bridge": self.show_bridges,
                "bridges": self.show_bridges,
                "interfaces": self.show_interfaces,
                "interfaces status": self.show_interfaces,
                "interfaces description": self.show_descriptions,
                "vlan": self.show_vlans,
                "vlans": self.show_vlans,
                "vlan brief": self.show_vlans,
                "vlans brief": self.show_vlans,
                "mac address-table": self.show_mac_table,
                "running-config": self.show_running_config,
            }

            handler = commands.get(command)

            if handler:
                handler()
            else:
                print(f"% Unknown show command: {command}")

        except (RuntimeError, ValueError) as e:
            print(f"% Error: {e}")

    def _require_bridge(self):
        if not self.bridge:
            print("% No bridge selected.")
            return False

        return True

    def show_version(self):
        print()
        print(self.ovs.version())
        print(f"Bridge: {self.bridge or 'none'}")
        print()

    def show_bridges(self):
        bridges = self.ovs.bridges()

        print()
        print(
            f"{'Bridge':<20}"
            f"{'Fail mode':<16}"
            f"{'Datapath':<12}"
            f"{'Selected'}"
        )
        print("-" * 75)

        for bridge in bridges:
            fail_mode = self.ovs.get_field(
                "Bridge", bridge, "fail_mode"
            )

            datapath = self.ovs.get_field(
                "Bridge", bridge, "datapath_type"
            )

            selected = "*" if bridge == self.bridge else ""

            print(
                f"{bridge:<20}"
                f"{fail_mode:<16}"
                f"{datapath or 'system':<12}"
                f"{selected}"
            )

        print()

    def show_interfaces(self):
        if not self._require_bridge():
            return

        interfaces = self.ovs.interfaces(self.bridge)

        print()
        print(
            f"{'Port':<22}"
            f"{'VLAN':<10}"
            f"{'Mode':<9}"
            f"{'Type':<12}"
            f"{'Status':<12}"
            f"{'MTU':<7}"
            f"{'OFPort'}"
        )
        print("-" * 95)

        for item in interfaces:
            if item["admin"] != "up":
                status = "disabled"
            elif item["link"] == "up":
                status = "connected"
            else:
                status = "notconnect"

            print(
                f"{item['name']:<22}"
                f"{item['vlan']:<10}"
                f"{item['mode']:<9}"
                f"{item['type']:<12}"
                f"{status:<12}"
                f"{item['mtu']:<7}"
                f"{item['ofport']}"
            )

        print()

    def show_descriptions(self):
        if not self._require_bridge():
            return

        interfaces = self.ovs.interfaces(self.bridge)

        print()
        print(f"{'Interface':<24} Description")
        print("-" * 70)

        for item in interfaces:
            print(
                f"{item['name']:<24}"
                f"{item['description'] or '-'}"
            )

        print()

    def show_vlans(self):
        if not self._require_bridge():
            return

        interfaces = self.ovs.interfaces(self.bridge)
        vlans = {}

        for item in interfaces:
            if item["tag"] != "-":
                vlan = item["tag"]

                vlans.setdefault(vlan, []).append(
                    (item["name"], item["type"])
                )

            if item["trunks"] != "-":
                for vlan in item["trunks"].split(","):
                    vlan = vlan.strip()

                    if vlan:
                        vlans.setdefault(vlan, []).append(
                            (item["name"], item["type"])
                        )

        print()
        print(f"{'VLAN':<10}{'Name':<16}{'Ports'}")
        print("-" * 75)

        for vlan in sorted(vlans, key=lambda x: int(x)):
            ports = ", ".join(
                f"{name} ({kind})" if kind == "internal" else name
                for name, kind in vlans[vlan]
            )

            print(f"{vlan:<10}{'VLAN' + vlan:<16}{ports}")

        print()

    def show_mac_table(self):
        if not self._require_bridge():
            return

        entries = self.ovs.mac_table(self.bridge)

        print()
        print(
            f"{'VLAN':<8}"
            f"{'MAC Address':<20}"
            f"{'Type':<10}"
            f"{'Ports':<22}"
            f"{'Age'}"
        )
        print("-" * 75)

        for item in entries:
            print(
                f"{item['vlan']:<8}"
                f"{item['mac']:<20}"
                f"{'dynamic':<10}"
                f"{item['port']:<22}"
                f"{item['age']}"
            )

        print()

    def show_running_config(self):
        if not self._require_bridge():
            return

        interfaces = self.ovs.interfaces(self.bridge)

        print()
        print("!")
        print("! Open vSwitch configuration")
        print(f"! Bridge: {self.bridge}")
        print("!")

        fail_mode = self.ovs.get_field(
            "Bridge", self.bridge, "fail_mode"
        )

        print(f"bridge {self.bridge}")
        print(f" fail-mode {fail_mode or 'default'}")

        vlans = sorted({
            item["tag"]
            for item in interfaces
            if item["tag"] != "-"
        })

        for vlan in vlans:
            print()
            print(f"vlan {vlan}")
            print(f" name VLAN{vlan}")

        for item in interfaces:
            print()
            print(f"interface {item['name']}")

            if item["name"] == self.bridge:
                print(" ! Local bridge interface")
                continue

            if item["description"]:
                print(f" description {item['description']}")

            if item["type"] == "internal":
                print(" ovs interface type internal")
                if item["tag"] != "-":
                    print(f" ovs internal vlan {item['tag']}")
                continue

            if item["mode"] == "access":
                print(" switchport mode access")
                print(f" switchport access vlan {item['tag']}")

            elif item["mode"] == "trunk":
                print(" switchport mode trunk")

                if item["trunks"] == "-":
                    print(" switchport trunk allowed vlan all")
                else:
                    print(
                        " switchport trunk allowed vlan "
                        f"{item['trunks']}"
                    )

            if item["admin"] == "up":
                print(" no shutdown")
            else:
                print(" shutdown")

        print()
        print("!")
