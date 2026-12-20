# Dataset dictionary

## synthetic_hardware_runs.csv (60 observations)
| Field | Unit / type | Meaning |
|---|---|---|
| run_id | string | Unique synthetic run identifier |
| device_id | string | Fictional device configuration identifier |
| device_class | category | Smartphone, Laptop or Tablet |
| source_type | category | SYNTHETIC for every row in this package |
| workload_id | string | Fixed demonstration workload label |
| benchmark_version | string | Local prototype version label |
| ambient_temp_c | °C | Synthetic ambient test temperature |
| cpu_score | score | Illustrative CPU benchmark observation |
| memory_bandwidth_gbps | GB/s | Illustrative memory throughput |
| storage_read_mbps | MB/s | Illustrative sequential read throughput |
| sustained_cpu_score | score | Illustrative score under sustained workload |
| idle_power_w | W | Illustrative idle power |
| load_power_w | W | Illustrative workload power |
| peak_temp_c | °C | Illustrative peak device temperature |
| throttle_events_per_30min | count | Illustrative throttle event count in 30 minutes |
| stress_errors_per_100 | count | Illustrative errors in 100 hypothetical stress checks |

## synthetic_device_metadata.csv (12 devices)
`device_id`, `device_class`, `illustrative_price_inr`, `source_type`, `note`. Price is fictional and used only to demonstrate affordability scoring.
