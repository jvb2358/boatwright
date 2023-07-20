import json
import os

# Get the home directory
home_dir = os.path.expanduser("~")

config_file = home_dir+"/QuantPyle/config.json"

with open(config_file, 'r') as f:
    config_data = json.load(f)