"""Windows shim: the Nebius Python SDK asks for `certifi-win32` (no longer on PyPI) to find
root certificates. Point it at certifi's bundle instead."""
import types

import certifi

wincerts = types.SimpleNamespace(where=certifi.where)
