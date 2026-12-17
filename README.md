# SDN Network Automation Lab

**Edmundo Albarracín · Telecommunications Engineering**

A containerized educational software-defined networking lab using Ryu, Mininet, Open vSwitch and OpenFlow 1.3. Compares tree and spine-leaf topologies, controller-based shortest-path forwarding, directed MAC-based filtering and link-failure behavior.

## Architecture
```mermaid
flowchart TD
  C[Ryu controller: BFS, ACL, topology discovery] <-->|OpenFlow 1.3| S[Open vSwitch switches]
  S <--> H[Mininet hosts]
  C --> R[REST API on loopback]
  H --> E[UDP verification / CSV]
```

| Topology | Switches | Hosts | Inter-switch links |
|---|---:|---:|---:|
| Binary tree | 10 | 10 | 9 |
| Spine-leaf | 5 spines + 5 leaves | 10 | 25 |

The controller discovers links using LLDP, builds a directed adjacency graph, selects shortest paths with BFS, installs IPv4 flow entries and invalidates its routes on topology changes. Firewall rules are directional; ARP is handled separately, so ICMP round trips are not equivalent to one-way UDP.

## Repository layout
- `controller/`: four Ryu applications and shared pure routing/policy logic.
- `topologies/`: Mininet tree/spine-leaf and an automated 90-pair UDP verifier.
- `ryu/`, `mininet/`, `docker-compose.yml`: isolated lab runtime.
- `tests/`: routing, directed policy and archived evidence regression tests.
- `results/historical/`: original anonymized lab CSVs.
- `results/verified/`: offline model outputs, not a packet capture.
- `docs/`: lab guide, validation, limitations and publication review.

## Quick start (no Docker required for model tests)
Python 3.12; standard library only.
```bash
python -m unittest discover -s tests -v
python -m controller.report
```
The latter generates an expected 90-flow policy matrix and connectivity summary in `results/generated/`.

## Run the actual emulation
Use a dedicated Linux VM/host with Docker Engine, Compose v2 and Open vSwitch kernel support. Mininet container requires elevated privileges; do not run on a production host. Windows users should use a Linux VM with compatible kernel modules. See [lab guide](docs/LAB_GUIDE.md).

```bash
sudo modprobe openvswitch
mkdir -p results/generated
docker compose build
CONTROLLER_APP=Firewall_SpineLeaf.py docker compose up -d ryu
docker compose run --rm mininet python3 -m topologies.verify --topology spineleaf --mode firewall
docker compose down
```

Repeat with `Firewall_Arbol.py` / `--topology tree`. For unrestricted routing use `Router_Arbol.py` or `Router_SpineLeaf.py` and `--mode router`. The UDP verifier writes measured observations and returns nonzero on any mismatch.

## Archived experimental evidence
The two supplied UDP CSVs each report **90/90 matching directed decisions**, including 67 allowed and 23 denied. Each row has been independently checked against the policy, including all unique directed pairs. The original academic report also describes ICMP round-trip success: 50/90 under the asymmetric firewall and 90/90 before filtering. The original report describes spine-leaf alternate-path recovery after a partial failure and loss on full leaf isolation.

These are historical lab results, not current live tests. The newly added offline tests validate BFS and policy decisions; both firewall topologies passed the manual Docker/Mininet integration workflow on GitHub Actions (18 December 2026). The project is not a production firewall or a throughput benchmark.

## CI / Security
GitHub Actions runs offline checks and uploads model results. Manual integration workflow builds images and runs both firewall topologies on a compatible Linux runner; both integration jobs passed; see [GitHub Actions](https://github.com/edmundito012/sdn-network-automation-lab/actions). Ryu 4.34 and its Python 3.8 stack are legacy; use only for isolated academic reproduction. See [publication review](docs/PUBLICATION.md).

## Authorship
Academic lab project adapted for a professional portfolio. Ryu/Mininet are external dependencies. Instructor starter files and original GUI assets are excluded. The author confirmed ownership of the retained router/firewall and topology implementations and authorized their publication. No blanket project license is granted.
