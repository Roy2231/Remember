"""Plugin loading.

A plugin is an ordinary Python module that, when imported, registers things:

    import llm, connectors
    llm.register_provider(MyProvider())
    connectors.register_source("notion", load_notion)

Two ways to have it loaded at startup:

* list it in the ``REMEMBER_PLUGINS`` env var (comma-separated module paths), or
* publish a package that declares an entry point in the ``remember.plugins`` group.
"""
import importlib
import logging
import os
from importlib.metadata import entry_points

logger = logging.getLogger(__name__)

ENTRY_POINT_GROUP = "remember.plugins"
_loaded = []


def load_plugins():
    """Import every configured plugin once. A broken plugin is logged, never fatal."""
    names = [n.strip() for n in os.environ.get("REMEMBER_PLUGINS", "").split(",") if n.strip()]
    for name in names:
        if name in _loaded:
            continue
        try:
            importlib.import_module(name)
            _loaded.append(name)
            logger.info(f"Loaded plugin {name}")
        except Exception as e:
            logger.error(f"Plugin {name} failed to load: {e}")
    for ep in entry_points(group=ENTRY_POINT_GROUP):
        key = f"entry-point:{ep.name}"
        if key in _loaded:
            continue
        try:
            ep.load()
            _loaded.append(key)
            logger.info(f"Loaded plugin {ep.name} ({ep.value})")
        except Exception as e:
            logger.error(f"Plugin {ep.name} failed to load: {e}")
    return list(_loaded)
