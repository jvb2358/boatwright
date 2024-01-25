.. _installation:

Installation
============

Presently, Marina is being maintained as a private repository. 
Access is available upon request to early testers;
please email armada.trading.tech@gmail.com detailing yourself or organization and intended use case.

1. Clone the package:
::
    git clone https://github.com/jvb2358/Marina.git

2. intall the package and dependencies:
::
    pip install ~/Marina

3. Configure 3rd party API keys by creating ~/Marina/config.json file (Optional but recommended)
::
    {
        "DATA_DIR": "~/Marina_Data",
        "COINBASE": {
            "key": "users_api_key_here",
            "secret": "users_secret_api_key_here"
        },
        "ALPACA": {
            "key": "users_api_key_here",
            "secret": "users_secret_api_key_here"
        },
        "ALPACA_PAPER": {
            "key": "users_api_key_here",
            "secret": "users_secret_api_key_here"
        }
    }

Dependencies:
~~~~~~~~~~~~~

- numpy
- pandas
- tqdm
- multiprocess
- websockets
- requests
- matplotlib
- mplcursors






    