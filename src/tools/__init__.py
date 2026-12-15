class InvalidToolArgument(ValueError):
    """Raised when a tool receives an argument that fails validation before
    any network call is made."""
