class ConfigureCommands:

    def do_configure(self, arg):
        """Enter global configuration mode."""

        if arg.strip() != "terminal":
            print("Usage: configure terminal")
            return

        if self.mode != "exec":
            print("% Already in configuration mode.")
            return

        if not self.bridge:
            print("% No bridge selected.")
            return

        self.mode = "config"
        self.interface = None
        self.update_prompt()

    def do_end(self, arg):
        """Return to privileged EXEC mode."""

        self.mode = "exec"
        self.interface = None
        self.update_prompt()

    def do_exit(self, arg):
        """Exit current configuration mode."""

        if self.mode == "config-if":
            self.mode = "config"
            self.interface = None
            self.update_prompt()

        elif self.mode == "config":
            self.mode = "exec"
            self.interface = None
            self.update_prompt()

        else:
            return True

    def complete_configure(self, text, line, begidx, endidx):
        if self.mode != "exec":
            return []

        parts = line[:begidx].strip().split()

        if parts != ["configure"]:
            return []

        return self._complete_prefix(text, ["terminal"])
