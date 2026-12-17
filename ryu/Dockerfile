FROM python:3.8-slim-bullseye
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/opt/lab
WORKDIR /opt/lab
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir "pip<24" "setuptools==65.5.1" wheel && \
    pip install --no-cache-dir -r /tmp/requirements.txt
EXPOSE 6653 8080
