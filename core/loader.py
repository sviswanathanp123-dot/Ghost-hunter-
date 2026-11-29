import json
import pandas as pd


def load_config(app_dir):
    path = app_dir + "/config.json"
    with open(path) as f:
        data = json.load(f)
    return data


def load_data(app_dir, config):
    df = pd.read_csv(app_dir + "/sample_data.csv")

    rename_map = {}
    for role, csv_col in config["columns"].items():
        if csv_col is not None:
            rename_map[csv_col] = role

    df = df.rename(columns=rename_map)
    return df