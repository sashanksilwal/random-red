FROM python:3.9-slim@sha256:2d97f6910b16bd338d3060f261f53f144965f755599aab1acda1e13cf1731b1b
COPY requirements.txt /opt/screening/requirements.txt
RUN python -m pip install --no-cache-dir -r /opt/screening/requirements.txt
ENV PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
WORKDIR /work
