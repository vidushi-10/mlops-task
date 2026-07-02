# MLOps Batch Job — Rolling Mean Signal Pipeline

A batch job reading OHLCV data, computing a rolling mean on `close`, deriving
a binary signal from it, and writing structured metrics + logs. Runs are
deterministic and reproducible (seeded via config).

## What it does

1. Loads and validates `config.yaml` (`seed`, `window`, `version`), sets `numpy.random.seed(seed)`.
2. Loads and validates `data.csv` (file exists, readable, non-empty, has a `close` column).
3. Computes `rolling_mean = close.rolling(window).mean()`. The first `window - 1`
   rows have no rolling mean (not enough history) — these are left as `NaN` and
   excluded from the signal-rate calculation.
4. Generates `signal = 1 if close > rolling_mean else 0` for every row where the
   rolling mean is defined.
5. Writes `metrics.json` (success or error shape) and a detailed `run.log`.

## Requirements

- Python 3.9+
- See `requirements.txt` (numpy, pandas, pyyaml)

## Local run

```bash
pip install -r requirements.txt
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

The provided `data.csv` (10,000 rows of minute-level OHLCV data) is included
in this repo.

## Docker

```bash
docker build -t mlops-task .
docker run --rm mlops-task
```

The image bundles `data.csv` and `config.yaml`, runs the job with the required
CLI invocation, prints the final metrics JSON to stdout, and writes
`metrics.json` / `run.log` inside the container. Exit code is `0` on success,
non-zero on failure.

## Example `metrics.json` (success)

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4991,
  "latency_ms": 59,
  "seed": 42,
  "status": "success"
}
```

## Example `metrics.json` (error)

```json
{
  "version": "v1",
  "status": "error",
  "error_message": "[Errno 2] No such file or directory: 'missing.csv'"
}
```

`metrics.json` is always written, in both the success and error paths.

## Assumptions

- The first `window - 1` rows (insufficient history for a rolling mean) are
  assigned `NaN` for `signal` and excluded from `signal_rate`; they are still
  counted in `rows_processed`, which reflects total rows read.
- The provided dataset was exported with each line wrapped in quotes (a
  spreadsheet-export artifact that makes CSV parsers read it as one column);
  the copy in this repo has those wrapping quotes stripped so it parses as a
  normal 7-column CSV. No values were changed.
- Config validation only checks for the presence of `seed`, `window`, and
  `version`; type coercion is left to PyYAML's native parsing.
