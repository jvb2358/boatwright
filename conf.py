import json
import os

# Get the home directory
home_dir = os.path.expanduser("~")

config_file = home_dir+"/boatwright/config.json"
if os.path.isfile(config_file):
    with open(config_file, 'r') as f:
        config_data = json.load(f)
else:
    config_data= {}