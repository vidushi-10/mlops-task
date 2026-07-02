"""Minimal MLOps-style batch job: rolling-mean signal generation with metrics + logging."""
import argparse
import json
import logging
import sys
import time

import numpy as np
import pandas as pd
import yaml

REQUIRED_CONFIG_FIELDS = ("seed", "window", "version")


def setup_logging(log_file: str) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(log_file, mode="w"), logging.StreamHandler(sys.stdout)],
    )


def load_config(config_path: str) -> dict:
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    if not isinstance(config, dict):
        raise ValueError("Config.yaml file found empty or not a valid YAML mapping")

    missing = [field for field in REQUIRED_CONFIG_FIELDS if field not in config]
    if missing:
        raise ValueError(f"Config missing required field(s): {', '.join(missing)}")

    return config


def load_dataset(input_path: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(input_path)
    except pd.errors.EmptyDataError:
        raise ValueError(f"Input file '{input_path}' is empty")
    except pd.errors.ParserError as e:
        raise ValueError(f"Input file '{input_path}' is not valid CSV: {e}")

    if df.empty:
        raise ValueError(f"Input file '{input_path}' contains no rows")

    if "close" not in df.columns:
        raise ValueError("Input dataset is missing required column: 'close'")

    return df


def write_metrics(output_path: str, metrics: dict) -> None:
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Rolling-mean signal batch job")
    parser.add_argument("--input", required=True, help="Path to input CSV (OHLCV)")
    parser.add_argument("--config", required=True, help="Path to YAML config")
    parser.add_argument("--output", required=True, help="Path to write metrics JSON")
    parser.add_argument("--log-file", required=True, help="Path to write log file")
    args = parser.parse_args()

    setup_logging(args.log_file)
    start_time = time.perf_counter()
    logging.info("Job's started")

    version = "v1"  # fallback used only if config fails to load before this point
    try:
        config = load_config(args.config)
        version = config["version"]
        seed, window = config["seed"], config["window"]
        np.random.seed(seed)
        logging.info(f"Config.yaml loaded and validated: seed={seed}, window={window}, version={version}")

        df = load_dataset(args.input)
        logging.info(f"Rows loaded: {len(df)}")

        df["rolling_mean"] = df["close"].rolling(window=window).mean()
        logging.info(f"Rolling mean computed on 'close' with window={window}")

        df["signal"] = (df["close"] > df["rolling_mean"]).astype(int)
        df.loc[df["rolling_mean"].isna(), "signal"] = np.nan
        logging.info("Signal generated: 1 if close > rolling_mean else 0 (NaN where rolling_mean undefined)")

        valid_signals = df["signal"].dropna()
        rows_processed = len(df)
        signal_rate = float(valid_signals.mean())
        latency_ms = int((time.perf_counter() - start_time) * 1000)

        metrics = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success",
        }
        logging.info(f"Metrics summary: {metrics}")
        write_metrics(args.output, metrics)
        logging.info("Job ended: status=success")
        print(json.dumps(metrics, indent=2))
        sys.exit(0)

    except Exception as e:
        logging.exception(f"Job failed: {e}")
        metrics = {"version": version, "status": "error", "error_message": str(e)}
        write_metrics(args.output, metrics)
        logging.info("Job ended: status=error")
        print(json.dumps(metrics, indent=2))
        sys.exit(1)


if __name__ == "__main__":
    main()
