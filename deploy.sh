#!/usr/bin/env bash
# Pull latest code, reinstall the systemd unit, restart the service. Run as root from the repo (/opt/train-alert).
set -euo pipefail
cd "$(dirname "$0")"

git pull --ff-only
install -m 644 train_alert.service /etc/systemd/system/train_alert.service
systemctl daemon-reload
systemctl enable train_alert.service
systemctl restart train_alert.service
systemctl --no-pager status train_alert.service
