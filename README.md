# droplet_optimizer

[![CI](https://github.com/henriqelol/droplet_optimizer/actions/workflows/ci.yml/badge.svg)](https://github.com/henriqelol/droplet_optimizer/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![DigitalOcean API](https://img.shields.io/badge/DigitalOcean-API%20v2-0080FF?logo=digitalocean&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Rightsizing recommendations for DigitalOcean Droplets, based on their actual CPU, memory and disk usage.

droplet_optimizer reads the monitoring metrics of every Droplet in an account, analyzes them over 24-hour, 7-day and
14-day windows, and produces a Markdown report stating, for each Droplet, whether it should be downsized, upsized or
kept as is, along with a suggested size.

## Features

- Lists every Droplet in the account through the DigitalOcean API v2, with pagination.
- Converts raw monitoring data into usage percentages: CPU from the cumulative per-mode counters, memory from total
  and available memory, disk from the root filesystem.
- Distinguishes sustained saturation from isolated spikes, so a short burst does not trigger an upsize.
- Suggests new vCPU, memory and disk sizes, and flags Droplets without monitoring data instead of guessing.
- Writes a timestamped Markdown report to `reports/`, ready to attach to a ticket or an infrastructure change.

## How it works

```mermaid
flowchart LR
    A[DigitalOcean API] --> B[Collector<br/>Droplets and metrics]
    B --> C[Analyzer<br/>usage per window]
    C --> D[Recommendation<br/>rules]
    D --> E[Markdown report]
```

### Decision rules

Size recommendations use the 14-day window; disk usage uses the most recent sample.

| Condition | Recommendation |
| --- | --- |
| Peak CPU below 30% and peak memory below 50% | Downsize: half the vCPUs (min. 1) and half the memory (min. 512 MB) |
| CPU or memory above 85% in at least 20% of the samples | Upsize: double the vCPUs (max. 16) and the memory (max. 64 GB) |
| Values above 85% in fewer than 20% of the samples | Keep: isolated spike |
| No CPU metrics available | No size recommendation; the report flags it |
| Disk usage below 20% | Reduce to about 3× the used space (min. 20 GB), via snapshot |
| Disk usage above 80% | Increase to about 3× the used space |

Thresholds are defined in [`analyzer/recommendation.py`](analyzer/recommendation.py) and can be adjusted to fit your
workloads.

## Getting started

### Requirements

- Python 3.10 or later
- A DigitalOcean API token with read access ([create one](https://cloud.digitalocean.com/account/api/tokens))
- The [DigitalOcean metrics agent](https://docs.digitalocean.com/products/monitoring/how-to/install-metrics-agent/)
  installed on the Droplets; without it, the API returns no memory or disk data

### Installation

```bash
git clone https://github.com/henriqelol/droplet_optimizer.git
cd droplet_optimizer
make install
```

### Usage

```bash
export DIGITALOCEAN_TOKEN="your-token"
make run
```

The report is written to `reports/report_droplets_<timestamp>.md`. When a Droplet has no disk metrics, the script asks
for the disk usage percentage in the terminal; in non-interactive runs (cron, CI) the disk recommendation is skipped.

### Sample report

Illustrative output for a single Droplet. Report messages are currently written in Portuguese.

```markdown
## Droplet: api-staging (412345678)
- Region: nyc3
- Size: s-4vcpu-8gb | vCPUs: 4 | Memory: 8192 MB | Disk: 160 GB
- Recommendation: YES
  - Reason: Uso baixo de CPU e memória — possível redução de tamanho
  - Suggested: vCPUs=2, MemoryMB=4096
  - Disk Suggestion: Reduce para 28.8 GB (uso de disco baixo (6.00%))
```

## Project structure

```
droplet_optimizer/
├── main.py         # Orchestrates collection, analysis and reporting
├── collector/      # DigitalOcean API clients and metric conversions
├── analyzer/       # Per-window evaluation and recommendation rules
├── report/         # Markdown report generation
├── tests/          # Unit tests for conversions and rules
└── logger.py       # Console and file logging (logs/)
```

## Development

| Command | Description |
| --- | --- |
| `make install` | Create the virtual environment and install dependencies |
| `make run` | Run the analysis |
| `make test` | Run the unit tests |
| `make clean-all` | Remove the virtual environment, reports and caches |

Every pull request runs `ruff` and the test suite on Python 3.10 and 3.12.

## Roadmap

- Suggest the exact DigitalOcean size slug (e.g. `s-2vcpu-4gb`) with the estimated monthly savings
- Export reports as JSON and CSV
- English report messages

## Contributing

Issues and pull requests are welcome. For larger changes, please open an
[issue](https://github.com/henriqelol/droplet_optimizer/issues) first to discuss the approach.

## License

Released under the [MIT License](LICENSE).
