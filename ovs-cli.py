#!/usr/bin/env python3

import sys

from ovs_cli.app import OVSCLI


if __name__ == "__main__":
    try:
        OVSCLI().cmdloop()
    except (RuntimeError, KeyboardInterrupt) as e:
        print(f"\n% {e}")
        sys.exit(1)
