# Validation
Local Python 3.12: 8 unittest methods passed. This includes all 90 model pairs, directed/asymmetric rules, BFS tree disconnection, spine-leaf reroute and isolation, syntax, topology host-port and link-count validation and independent audit of both original 90-row CSVs. Model-generated artifacts are in results/verified; they are not new packet measurements. Docker and Mininet were not available in the original local preparation environment. Subsequent GitHub Actions validation established successful integration on a Linux runner; archived results remain separate from new live measurements.

## GitHub Actions (18 December 2026)

- Initial CI passed: [run 50182143157](https://github.com/edmundito012/sdn-network-automation-lab/actions/runs/50182143157).
- Manual Docker/Mininet integration passed both firewall topology jobs (tree and spine-leaf), 2/2, in 3 min 23 s. See [Actions history](https://github.com/edmundito012/sdn-network-automation-lab/actions) and associated result artifacts.
- These are lab validation results, not production throughput or security certification.
