"""
Plugin manager.
Scans modules/ directory, loads any subpackage exposing get_plugin().
Plugins are optional — a missing get_plugin() is silently skipped.
"""
import importlib
import pkgutil
from pathlib import Path
from typing import Dict, Any


class PluginManager:
    def __init__(self):
        self.plugins: Dict[str, Any] = {}

    def load_all(self, modules_package="modules") -> Dict[str, Any]:
        """Discover and load all plugins."""
        pkg_path = Path(modules_package)
        if not pkg_path.exists():
            print("[PluginManager] modules/ directory not found.")
            return {}

        for subdir in sorted(pkg_path.iterdir()):
            if not subdir.is_dir():
                continue
            if subdir.name.startswith("_"):
                continue
            init_file = subdir / "__init__.py"
            if not init_file.exists():
                continue

            module_name = f"{modules_package}.{subdir.name}"
            try:
                mod = importlib.import_module(module_name)
                if hasattr(mod, "get_plugin"):
                    plugin_info = mod.get_plugin()
                    name = plugin_info.get("name", subdir.name)
                    self.plugins[name] = plugin_info
                    print(f"[PluginManager] Loaded: {name}")
            except Exception as e:
                print(f"[PluginManager] Failed to load {module_name}: {e}")

        return self.plugins