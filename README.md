# ovs-cli

Cisco IOS-style command-line interface for managing Open vSwitch.

`ovs-cli` provides an interactive CLI with familiar network switch commands for inspecting and configuring Open vSwitch bridges, interfaces, VLANs, and MAC address tables.

The project uses the Open vSwitch Python IDL library to interact with OVSDB.

## Features

- Cisco IOS-style command-line interface.
- Privileged EXEC and configuration modes.
- Context-aware command auto-completion, including dynamic completion of bridges, interfaces, VLAN IDs, and MAC addresses.
- Display Open vSwitch version and bridge information.
- Manage multiple bridges and select the active bridge context.
- Display interface status, VLAN mode, MTU, and OpenFlow port number.
- Display interface descriptions.
- Display VLAN summaries and detailed VLAN membership information.
- Display the MAC address table with optional VLAN, port, and MAC address filters.
- Display the current configuration.
- Configure interface descriptions.
- Configure access and trunk ports.
- Configure allowed VLANs on trunk ports.
- Apply configuration changes directly through OVSDB.

## Requirements

- Ubuntu 24.04 or another compatible Linux distribution.
- Python 3.
- Open vSwitch.
- Open vSwitch Python bindings.
- Root privileges to access the OVSDB socket.

## Installation

Install the required packages:

```bash
sudo apt update
sudo apt install openvswitch-switch python3-openvswitch
```

Clone the repository:

```bash
git clone https://github.com/lovingfox/ovs-cli.git
cd ovs-cli
```

Make the CLI executable:

```bash
chmod +x ovs-cli.py
```

## Usage

Run the CLI with root privileges:

```bash
sudo ./ovs-cli.py
```

The CLI starts in privileged EXEC mode:

```text
hostname#
```

Root privileges are required to access the Open vSwitch database socket.

## Commands

### Privileged EXEC mode

| Command | Description |
| --- | --- |
| `show version` | Display Open vSwitch version and database schema |
| `show bridges` | Display all bridges |
| `show bridge <name>` | Display detailed information about a bridge |
| `bridge <name>` | Select the active bridge |
| `show interfaces` | Display interface status |
| `show interfaces status` | Display interface status |
| `show interfaces description` | Display interface descriptions |
| `show vlans` | Display a summary of all VLANs |
| `show vlan <id>` | Display detailed information about a VLAN |
| `show mac address-table` | Display the MAC address table |
| `show mac address-table vlan <id>` | Filter MAC entries by VLAN |
| `show mac address-table port <name>` | Filter MAC entries by port |
| `show mac address-table address <mac>` | Filter MAC entries by MAC address |
| `show running-config` | Display the current configuration |
| `configure terminal` | Enter global configuration mode |
| `write memory` | Display configuration persistence information |
| `quit` | Exit the CLI |

MAC address table filters can be combined:

```text
hostname# show mac address-table vlan 100 port vnet4
hostname# show mac address-table port vnet4 address 52:54:00:5c:0d:67
hostname# show mac address-table vlan 100 port vnet4 address 52:54:00:5c:0d:67
```

### Bridge selection

The CLI supports multiple Open vSwitch bridges. Select a bridge before inspecting or configuring its interfaces:

```text
hostname# show bridges

hostname# bridge br0
hostname[br0]#
```

Bridge-specific commands operate on the currently selected bridge.

### Global configuration mode

Enter configuration mode:

```text
hostname[br0]# configure terminal
hostname[br0](config)#
```

Select an interface:

```text
hostname[br0](config)# interface vnet4
hostname[br0](config-if)#
```

### Interface configuration

Set an interface description:

```text
hostname[br0](config-if)# description Server connection
```

Remove an interface description:

```text
hostname[br0](config-if)# no description
```

Configure an access port:

```text
hostname[br0](config-if)# switchport mode access
hostname[br0](config-if)# switchport access vlan 100
```

Configure a trunk port:

```text
hostname[br0](config-if)# switchport mode trunk
```

Allow all VLANs on a trunk:

```text
hostname[br0](config-if)# switchport trunk allowed vlan all
```

Allow specific VLANs on a trunk:

```text
hostname[br0](config-if)# switchport trunk allowed vlan 100,101,200
```

Return to privileged EXEC mode:

```text
hostname[br0](config-if)# end
hostname[br0]#
```

## Command auto-completion

The CLI supports context-aware auto-completion using the Tab key.

Completion includes:

- Available commands and command continuations.
- Bridge names.
- Interface names.
- VLAN IDs configured on the selected bridge.
- MAC addresses and other values available in the MAC address table.

Available completion candidates depend on the current CLI mode and command context.

## Configuration

Configuration changes are applied directly to Open vSwitch through OVSDB.

Open vSwitch stores its configuration persistently in its database. A separate configuration save operation is not required.

The `write memory` command is provided for CLI compatibility and does not perform an additional save operation.

## Project structure

```text
ovs-cli/
├── ovs-cli.py
├── ovs_cli/
│   ├── __init__.py
│   ├── app.py
│   ├── backend.py
│   └── commands/
│       ├── __init__.py
│       ├── show.py
│       ├── configure.py
│       └── interface.py
├── README.md
├── LICENSE
└── .gitignore
```

## Development

This project is developed with the assistance of Large Language Models (LLMs). Parts of the source code and documentation are generated with LLM assistance.

The project is experimental. LLM-generated code may contain errors, and all changes should be reviewed and tested before use.

## Safety notice

Changing Open vSwitch configuration can affect network connectivity.

Be especially careful when modifying physical interfaces, bridge ports, and VLAN settings on a system that is currently in use.

Test configuration changes in an isolated environment whenever possible.

## License

This project is licensed under the MIT License.

See the [LICENSE](LICENSE) file for details.
