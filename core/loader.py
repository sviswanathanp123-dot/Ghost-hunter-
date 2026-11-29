import json
import io
import pandas as pd


def load_config(app_dir):
    """Read config.json from app_dir."""
    with open(f"{app_dir}/config.json") as f:
        return json.load(f)


def load_data(app_dir, config, csv_source=None):
    """Load CSV and return two DataFrames: role-renamed (for detection) and original (for output).

    csv_source: file path string or file-like object.
    Falls back to <app_dir>/sample_data.csv when None.
    """
    if csv_source is None:
        csv_source = f"{app_dir}/sample_data.csv"

    # Accept both file paths and uploaded file objects.
    if isinstance(csv_source, (str, bytes)):
        df_orig = pd.read_csv(csv_source)
    else:
        content = csv_source.read()
        df_orig = pd.read_csv(io.BytesIO(content) if isinstance(content, bytes) else io.StringIO(content))

    # Drop the truth column from the user-facing copy.
    truth_col = config.get("truth_column")
    truth_series = df_orig[truth_col].copy() if truth_col and truth_col in df_orig.columns else None

    # Build role → original-name rename map.
    rename_map = {csv_col: role for role, csv_col in config["columns"].items() if csv_col is not None}

    df_roles = df_orig.rename(columns=rename_map)

    return df_roles, df_orig, truth_series
