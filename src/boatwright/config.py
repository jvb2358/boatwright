import os
import json
from platformdirs import user_config_dir

# Respect an environment variable override, otherwise use the platform-appropriate
# user config directory (e.g. ~/.config/boatwright on Linux,
# ~/Library/Application Support/boatwright on macOS,
# %APPDATA%\boatwright on Windows).
_config_dir = os.environ.get(
    "BOATWRIGHT_CONFIG_DIR",
    user_config_dir("boatwright")
)
config_file = os.path.join(_config_dir, "config.json")

config_data: dict = {}
if os.path.isfile(config_file):
    with open(config_file, "r") as f:
        config_data = json.load(f)
