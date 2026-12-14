# ovs-cli

Cisco IOS-style command-line interface for managing Open vSwitch.

`ovs-cli` provides an interactive CLI with familiar network switch commands
for inspecting and configuring Open vSwitch bridges, interfaces, and VLANs.

The project uses the Open vSwitch Python IDL library to interact with OVSDB.

## Features

- Cisco IOS-style command-line interface.
- Privileged EXEC and configuration modes.
- Display Open vSwitch version and bridge information.
- Display interface status, VLAN mode, MTU, and OpenFlow port number.
- Display interface descriptions.
- Display VLAN information.
- Display the MAC address table.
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
vaio#
```

Root privileges are required to access the Open vSwitch database socket.

## Commands

### EXEC mode

| Command | Description |
| --- | --- |
| `show version` | Display Open vSwitch version and database schema |
| `show bridge` | Display bridge information |
| `show bridges` | Display all bridges |
| `show interfaces` | Display interface status |
| `show interfaces status` | Display interface status |
| `show interfaces description` | Display interface descriptions |
| `show vlan brief` | Display VLAN information |
| `show mac address-table` | Display the MAC address table |
| `show running-config` | Display the current configuration |
| `configure terminal` | Enter global configuration mode |
| `write memory` | Display configuration persistence information |
| `quit` | Exit the CLI |

### Global configuration mode

Enter configuration mode:

```text
vaio# configure terminal
vaio(config)#
```

Select an interface:

```text
vaio(config)# interface vnet4
vaio(config-if)#
```

### Interface configuration

Set an interface description:

```text
vaio(config-if)# description Server connection
```

Remove an interface description:

```text
vaio(config-if)# no description
```

Configure an access port:

```text
vaio(config-if)# switchport mode access
vaio(config-if)# switchport access vlan 100
```

Configure a trunk port:

```text
vaio(config-if)# switchport mode trunk
```

Allow all VLANs on a trunk:

```text
vaio(config-if)# switchport trunk allowed vlan all
```

Allow specific VLANs on a trunk:

```text
vaio(config-if)# switchport trunk allowed vlan 100,101,200
```

Return to privileged EXEC mode:

```text
vaio(config-if)# end
vaio#
```

## Configuration

Configuration changes are applied directly to Open vSwitch through OVSDB.

Open vSwitch stores its configuration persistently in its database.
A separate configuration save operation is not required.

The `write memory` command is provided for CLI compatibility and
does not perform an additional save operation.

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

This project is developed with the assistance of Large Language Models
(LLMs). Parts of the source code and documentation are generated with
LLM assistance.

The project is experimental. LLM-generated code may contain errors,
and all changes should be reviewed and tested before use.

## Safety notice

Changing Open vSwitch configuration can affect network connectivity.

Be especially careful when modifying physical interfaces, bridge ports,
and VLAN settings on a system that is currently in use.

Test configuration changes in an isolated environment whenever possible.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
