# https://developers.home-assistant.io/docs/apps/configuration#app-dockerfile
# Base image and labels live here; build.yaml is no longer used.
ARG BUILD_FROM=ghcr.io/home-assistant/base-python:3.14-alpine3.24
# hadolint ignore=DL3006
FROM ${BUILD_FROM}

ENV \
    LANG=C.UTF-8 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --requirement /tmp/requirements.txt \
    && rm /tmp/requirements.txt

COPY smart_inspector /app/smart_inspector
COPY DOCS.md /app/smart_inspector/DOCS.md
COPY run.sh /run.sh
RUN chmod a+x /run.sh
WORKDIR /app
# license table of the installed packages, read by the documentation page
RUN python3 -m smart_inspector.licenses
CMD ["/run.sh"]

ARG BUILD_ARCH
ARG BUILD_DATE
ARG BUILD_DESCRIPTION
ARG BUILD_NAME
ARG BUILD_REF
ARG BUILD_REPOSITORY
ARG BUILD_VERSION
LABEL \
    io.hass.name="${BUILD_NAME}" \
    io.hass.description="${BUILD_DESCRIPTION}" \
    io.hass.arch="${BUILD_ARCH}" \
    io.hass.type="app" \
    io.hass.version="${BUILD_VERSION}" \
    org.opencontainers.image.title="${BUILD_NAME}" \
    org.opencontainers.image.description="${BUILD_DESCRIPTION}" \
    org.opencontainers.image.created="${BUILD_DATE}" \
    org.opencontainers.image.revision="${BUILD_REF}" \
    org.opencontainers.image.version="${BUILD_VERSION}"
