import os
import json

home_dir = os.path.expanduser("~")
config_file = home_dir+"/QuantPyle/config.json"
# print(config_file)
if os.path.isfile(config_file):
    with open(config_file, 'r') as f:
        config_data = json.load(f)
