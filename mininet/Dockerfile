FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive PYTHONPATH=/opt/lab
RUN apt-get update && apt-get install -y --no-install-recommends \
    mininet openvswitch-switch iproute2 iputils-ping net-tools python3 netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*
COPY start-ovs.sh /usr/local/bin/start-ovs
RUN chmod +x /usr/local/bin/start-ovs
WORKDIR /opt/lab
ENTRYPOINT ["/usr/local/bin/start-ovs"]
CMD ["bash"]
