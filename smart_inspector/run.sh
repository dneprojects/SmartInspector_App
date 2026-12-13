#!/usr/bin/with-contenv sh
# SUPERVISOR_TOKEN comes from the container environment.
exec python3 -m smart_inspector.web
