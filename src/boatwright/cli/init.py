import json
import os
from platformdirs import user_config_dir

_CONFIG_TEMPLATE = {
    "DATA_DIR": "~/HistoricalData",
    "DEFAULT_DATA_SOURCE": "ALPACA",
    "ALPACA": {
        "key": "",
        "secret": ""
    },
    "ALPACA_PAPER": {
        "key": "",
        "secret": ""
    },
    "COINBASE": {
        "key": "",
        "secret": ""
    },
    "POLYGON": {
        "key": "",
        "secret": ""
    },
    "TWELVEDATA": {
        "key": ""
    },
    "REDDIT": {
        "client_id": "",
        "client_secret": "",
        "user_agent": ""
    }
}


def init_config(force: bool = False) -> None:
    config_dir = os.environ.get(
        "BOATWRIGHT_CONFIG_DIR",
        user_config_dir("boatwright")
    )
    config_file = os.path.join(config_dir, "config.json")

    if os.path.isfile(config_file) and not force:
        print(f"Config file already exists at: {config_file}")
        print("Use --force to overwrite it.")
        return

    os.makedirs(config_dir, exist_ok=True)
    with open(config_file, "w") as f:
        json.dump(_CONFIG_TEMPLATE, f, indent=4)

    print(f"Config file created at: {config_file}")
    print("Fill in your API keys before using broker-connected features.")
