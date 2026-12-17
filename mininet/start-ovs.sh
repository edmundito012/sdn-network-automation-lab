#!/bin/bash
set -euo pipefail
mkdir -p /var/run/openvswitch /var/log/openvswitch
if [[ ! -f /etc/openvswitch/conf.db ]]; then
    ovsdb-tool create /etc/openvswitch/conf.db /usr/share/openvswitch/vswitch.ovsschema
fi
ovsdb-server --remote=punix:/var/run/openvswitch/db.sock --pidfile --detach
ovs-vsctl --no-wait init
ovs-vswitchd --pidfile --detach
for _ in $(seq 1 60); do
    if nc -z "${CONTROLLER_IP:-ryu}" "${CONTROLLER_PORT:-6653}"; then
        exec "$@"
    fi
    sleep 1
done
echo "Controller did not become available" >&2
exit 1
