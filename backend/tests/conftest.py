"""Keep guest tests independent of the developer's local provider switch."""
import os

# Authenticated fixtures explicitly enable session verification.
os.environ.setdefault("FINLIT_AUTH_ENABLED", "false")
