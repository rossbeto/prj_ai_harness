"""Error base classes and the exit codes the CLI maps them to."""

EXIT_OK = 0
EXIT_CHECK_FAILED = 1  # a check ran and found a problem
EXIT_ERROR = 2  # the harness could not do its job
EXIT_USAGE = 64  # wrong command line (BSD sysexits EX_USAGE)


class HarnessError(Exception):
    """Base for every expected error. The CLI prints the message and exits with `exit_code`."""

    exit_code: int = EXIT_ERROR


class ConfigError(HarnessError):
    """Invalid runtime configuration (HARNESS_* environment variables)."""


class WorkspaceError(HarnessError):
    """A path is invalid or outside the repository, or a file can't be read or written."""
