import re
import subprocess
import time
import socket

from ovs.db.idl import Idl, SchemaHelper, Transaction
from ovs.poller import Poller


class OVS:
    DESCRIPTION_KEY = "ovs-cli-description"

    REMOTE = "unix:/run/openvswitch/db.sock"
    SCHEMA = "/usr/share/openvswitch/vswitch.ovsschema"
    SOCKET_PATH = "/run/openvswitch/db.sock"

    def __init__(self):
        self._check_socket_access()

        helper = SchemaHelper(location=self.SCHEMA)
        helper.register_all()

        self.idl = Idl(self.REMOTE, helper)

        self._wait_initial_snapshot()

    def close(self):
        if self.idl is not None:
            self.idl.close()
            self.idl = None

    def _check_socket_access(self):
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)

        try:
            sock.connect(self.SOCKET_PATH)

        except PermissionError:
            raise RuntimeError(
                "Permission denied: cannot access OVSDB socket.\n"
                "Run this command with sudo: sudo ./ovs-cli.py"
            )

        except FileNotFoundError:
            raise RuntimeError(
                f"OVSDB socket not found: {self.SOCKET_PATH}\n"
                "Check whether Open vSwitch is running."
            )

        except ConnectionRefusedError:
            raise RuntimeError(
                "Connection refused by OVSDB socket.\n"
                "Check whether ovsdb-server is running."
            )

        except OSError as e:
            raise RuntimeError(
                f"Cannot connect to OVSDB socket: {e}"
            )

        finally:
            sock.close()

    def _wait_initial_snapshot(self, timeout=10):
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            self.idl.run()

            if (
                self.idl.has_ever_connected
                and self.idl.tables["Open_vSwitch"].rows
                and self.idl.tables["Bridge"].rows
            ):
                return

            poller = Poller()
            self.idl.wait(poller)
            poller.timer_wait(100)
            poller.block()

        raise RuntimeError(
            "Cannot connect to OVSDB or receive initial database snapshot"
        )

    def _refresh(self):
        self.idl.run()

    @staticmethod
    def _optional(value, default=""):
        """
        Convert an OVSDB optional value to a scalar.

        Optional values are represented as lists:
          []       -> default
          [value]  -> value
        """
        if isinstance(value, list):
            if not value:
                return default

            if len(value) == 1:
                return value[0]

        return value

    def _rows(self, table):
        self._refresh()

        try:
            return self.idl.tables[table].rows.values()
        except KeyError:
            raise RuntimeError(f"Unknown OVSDB table: {table}")

    def _find_row(self, table, record):
        rows = self._rows(table)

        if table == "Open_vSwitch" and record in (".", ""):
            for row in rows:
                return row

            raise RuntimeError("Open_vSwitch record not found")

        for row in rows:
            if getattr(row, "name", None) == record:
                return row

        raise RuntimeError(
            f"{table} record '{record}' not found"
        )

    def _find_bridge_port(self, bridge, port_name):
        """
        Find a Port belonging to the specified Bridge.

        Prevents configuration changes to ports belonging
        to another bridge.
        """
        bridge_row = self._find_row("Bridge", bridge)

        for port in bridge_row.ports:
            if port.name == port_name:
                return port

        raise RuntimeError(
            f"Port '{port_name}' does not belong to bridge '{bridge}'"
        )

    def _transaction(self, callback):
        self._refresh()

        txn = Transaction(self.idl)

        try:
            callback(txn)

            status = txn.commit_block()

            if status in (
                Transaction.SUCCESS,
                Transaction.UNCHANGED,
            ):
                return

            error = txn.get_error()

            raise RuntimeError(
                f"OVSDB transaction failed: "
                f"{Transaction.status_to_string(status)}"
                + (f": {error}" if error else "")
            )

        except Exception:
            if txn.status == Transaction.UNCOMMITTED:
                txn.abort()

            raise

    def bridges(self):
        return sorted(
            row.name
            for row in self._rows("Bridge")
        )

    def get(self, table, record, field):
        row = self._find_row(table, record)

        try:
            return getattr(row, field)
        except AttributeError:
            raise RuntimeError(
                f"Unknown field '{field}' in table '{table}'"
            )

    def get_field(self, table, record, field):
        value = self.get(table, record, field)

        if isinstance(value, list):
            if not value:
                return ""

            if len(value) == 1:
                return str(value[0])

            return ", ".join(str(item) for item in value)

        return str(value) if value is not None else ""

    def get_description(self, interface):
        try:
            row = self._find_row("Interface", interface)
            return row.external_ids.get(
                self.DESCRIPTION_KEY, ""
            )
        except RuntimeError:
            return ""

    def interfaces(self, bridge):
        if not bridge:
            raise RuntimeError("No bridge selected")

        bridge_row = self._find_row("Bridge", bridge)
        result = []

        for port in sorted(bridge_row.ports, key=lambda item: item.name):
            if not port.interfaces:
                continue

            # Одна строка на Port. Для обычных портов OVS
            # Port.interfaces содержит один Interface.
            interface = port.interfaces[0]

            tag_values = list(port.tag)
            trunk_values = sorted(port.trunks)

            tag = (
                str(tag_values[0])
                if tag_values
                else ""
            )

            trunks = ", ".join(
                str(vlan) for vlan in trunk_values
            )

            vlan_mode = self._optional(
                port.vlan_mode, ""
            )

            interface_type = interface.type or "system"

            ofport = self._optional(
                interface.ofport, ""
            )
            admin = self._optional(
                interface.admin_state, ""
            )
            link = self._optional(
                interface.link_state, ""
            )
            mtu = self._optional(
                interface.mtu, ""
            )

            if port.name == bridge:
                vlan = "all"
                mode = "internal"

            elif interface_type == "internal":
                vlan = tag or "all"
                mode = "internal"

            elif tag:
                vlan = tag
                mode = "access" if not trunks else "trunk"

            elif trunks:
                vlan = "trunk"
                mode = "trunk"

            else:
                vlan = "all"
                mode = "trunk"

            result.append({
                "name": port.name,
                "type": interface_type,
                "ofport": str(ofport),
                "admin": str(admin),
                "link": str(link),
                "mtu": str(mtu),
                "tag": tag or "-",
                "trunks": trunks or "-",
                "vlan_mode": vlan_mode or "-",
                "vlan": vlan,
                "mode": mode,
                "description": interface.external_ids.get(
                    self.DESCRIPTION_KEY, ""
                ),
            })

        return result

    def mac_table(self, bridge):
        if not bridge:
            raise RuntimeError("No bridge selected")

        try:
            result = subprocess.run(
                ["ovs-appctl", "fdb/show", bridge],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(e.stderr.strip() or str(e))

        interfaces = self.interfaces(bridge)

        ofport_map = {
            item["ofport"]: item["name"]
            for item in interfaces
        }

        entries = []

        pattern = re.compile(
            r"^\s*(\d+)\s+(\d+)\s+"
            r"([0-9a-fA-F:]{17})\s+(\d+)"
        )

        for line in result.stdout.splitlines():
            match = pattern.match(line)

            if not match:
                continue

            ofport, vlan, mac, age = match.groups()

            entries.append({
                "vlan": vlan,
                "mac": mac.lower(),
                "port": ofport_map.get(ofport, ofport),
                "age": age,
            })

        return entries

    def version(self):
        row = self._find_row("Open_vSwitch", ".")

        ovs_version = self._optional(
            row.ovs_version, "unknown"
        )
        db_version = self._optional(
            row.db_version, "unknown"
        )

        return (
            f"ovs-vsctl (Open vSwitch) {ovs_version}\n"
            f"DB Schema {db_version}"
        )

    def set_description(self, bridge, interface, description):
        port = self._find_bridge_port(bridge, interface)

        if not port.interfaces:
            raise RuntimeError(
                f"Port '{interface}' has no interfaces"
            )

        row = port.interfaces[0]

        external_ids = dict(row.external_ids)

        if description:
            external_ids[self.DESCRIPTION_KEY] = description
        else:
            external_ids.pop(self.DESCRIPTION_KEY, None)

        self._transaction(
            lambda txn: setattr(row, "external_ids", external_ids)
        )

    def set_access_vlan(self, bridge, interface, vlan):
        port = self._find_bridge_port(bridge, interface)

        def update(txn):
            port.tag = [int(vlan)]
            port.trunks = []
            port.vlan_mode = ["access"]

        self._transaction(update)

    def set_trunk_vlans(self, bridge, interface, vlans=None):
        port = self._find_bridge_port(bridge, interface)

        def update(txn):
            port.tag = []
            port.vlan_mode = ["trunk"]

            if vlans is None:
                port.trunks = []
            else:
                port.trunks = sorted(
                    set(int(vlan) for vlan in vlans)
                )

        self._transaction(update)
