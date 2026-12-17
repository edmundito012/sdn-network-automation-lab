# Reproduce the SDN lab
Use Bash on a dedicated Linux VM. Check Docker Compose and OVS support; privileges and host kernel are required. REST exposure is loopback-only (http://127.0.0.1:8890/stats/switches); no host packet sniffer is included. No credentials are needed.

## Scenarios
| Controller app | Topology option | Mode |
|---|---|---|
| Router_Arbol.py | tree | router |
| Router_SpineLeaf.py | spineleaf | router |
| Firewall_Arbol.py | tree | firewall |
| Firewall_SpineLeaf.py | spineleaf | firewall |

For each scenario: export CONTROLLER_APP to the chosen filename, run `docker compose up -d --force-recreate ryu`, run `docker compose run --rm mininet python3 -m topologies.verify --topology tree --mode firewall` (adapt arguments), then `docker compose down`. Expect 90 ALLOW for router, 67 ALLOW/23 DROP for firewall. The verifier sends UDP to each directed distinct pair, independently checks policy and exits 1 on discrepancies; it is a bounded reachability check, not a throughput or loss benchmark.

Interactive Mininet: instead of verifier, run `docker compose run --rm mininet python3 -m topologies.Topologia_arbol` or `python3 -m topologies.Topologia_spine_leaf` after launching corresponding controller. Inspect `nodes`, `links`, `pingall`, `sh ovs-ofctl -O OpenFlow13 dump-flows s1`. For spine-leaf router, run `h1 ping -c 4 h9`, `link s1 s10 down`, wait for link discovery expiry, retest, then `link s1 s10 up`. Verify reroute via flow dump/controller logs. Isolate a leaf by disabling all its spine links, then restore them. Clean up after each scenario.

## Limitations
Host MAC-to-port mappings are fixed by these topology scripts. No identity authentication, anti-spoofing, stateful filtering, production HA, encryption or latency benchmark is claimed. Link discovery and rule invalidation are asynchronous; convergence is not timed. No live packet verification was performed in the preparation workspace (Docker unavailable). If build fails because legacy dependencies or Ubuntu apt repositories change, record the error rather than declaring success. Versions are pinned for core Ryu packages; images/OS packages/transitive versions are not immutable.
