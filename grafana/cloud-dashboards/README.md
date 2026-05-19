# Grafana Cloud dashboards

JSON variants of the local dashboards in `../dashboards/` that have been
adapted for Grafana Cloud Free tier:

- Datasource references replaced with `${DS_PROMETHEUS}` placeholder so
  the Grafana Cloud Import wizard prompts to pick the hosted Prometheus.
- `__inputs` section added (required for the placeholder to render in
  the import dialog).
- `uid` and `title` suffixed with `-cloud` / `(Cloud)` so they don't
  collide with the local dashboard if both ever live in the same stack.

## How to import

1. Grafana Cloud → Dashboards → New → Import.
2. Either upload the file directly, or paste its contents into "Import
   via dashboard JSON model".
3. When prompted for the `DS_PROMETHEUS` datasource, pick
   `grafanacloud-<stack>-prom` (the hosted Prometheus that the backend
   pushes to via `infrastructure/observability/remote_write.py`).

These files are intentionally NOT loaded by the local Grafana provisioner
(`grafana/provisioning/dashboards/dashboards.yml` only watches
`grafana/dashboards/`), so the placeholder doesn't break the local stack.
