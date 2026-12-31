# Is self-hosted AI growing in Germany?

A test of one proxy: public certificate logs. Most public HTTPS sites leave a dated record of their hostname, so new names like `openwebui.example.de` hint at new installations.

| File | What it is |
|---|---|
| `fetch.py` | Gets hostnames from the public crt.sh database |
| `sort_owners.py` | Sorts domains by type of owner |
| `summary.py` | Prints the counts |
| `build_chart.py`, `chart_template.html` | Build the chart page, `../self-hosted-ai.html` |
| `slice_counts.csv` | Totals behind the chart |
| `data/` | Results; kept out of git because it lists private people's domains |

## Limits

- **Not proof of open-weight models.** Open WebUI can also use cloud models.
- **Public names only.** Internal servers and wildcard certificates are missing.
- **Bulk runs.** In 2026 two issuers covered thousands of parked domains. Domains with no other issuer are dropped, but some noise remains, mainly in May and August 2026.
- **First seen is not still running.**
- **Logs end in early October 2026** in this download (made 31 December 2026).
- **The company count is an estimate** from a random sample of 400 domains, read by simple rules.
- The Vaultwarden files in `data/history` hit the row cap and are incomplete. Use `data/slices` to compare tools.
