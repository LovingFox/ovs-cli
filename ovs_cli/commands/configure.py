class ConfigureCommands:

    def do_configure(self, arg):
        """Enter global configuration mode."""

        if arg.strip() != "terminal":
            print("Usage: configure terminal")
            return

        if self.mode != "exec":
            print("% Already in configuration mode.")
            return

        self.mode = "config"
        self.interface = None
        self.prompt = "vaio(config)# "

    def do_end(self, arg):
        """Return to privileged EXEC mode."""

        self.mode = "exec"
        self.interface = None
        self.prompt = "vaio# "

    def do_exit(self, arg):
        """Exit current configuration mode."""

        if self.mode == "config-if":
            self.mode = "config"
            self.interface = None
            self.prompt = "vaio(config)# "

        elif self.mode == "config":
            self.mode = "exec"
            self.interface = None
            self.prompt = "vaio# "

        else:
            return True
