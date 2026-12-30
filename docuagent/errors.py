"""Errors raised by DocuAgent."""


class DocuAgentError(Exception):
    """Base class for every error this package raises on purpose."""


class ToolError(DocuAgentError):
    """A tool was called with arguments it cannot use.

    These are the errors that go back to the model instead of ending the run,
    so it can correct its arguments or tell the reader what it could not do.
    """


class ModelError(DocuAgentError):
    """The model could not be reached, or answered in a shape we cannot read."""


class CorpusError(DocuAgentError):
    """The document folder is missing, empty or unreadable."""
