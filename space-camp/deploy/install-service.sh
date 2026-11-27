#!/bin/sh
# Install and start the Space Camp autostart service. Run with sudo.
set -e
cd "$(dirname "$0")"
cp spacecamp.service /etc/systemd/system/spacecamp.service
systemctl daemon-reload
systemctl enable spacecamp.service
systemctl restart spacecamp.service
systemctl --no-pager --lines=5 status spacecamp.service
