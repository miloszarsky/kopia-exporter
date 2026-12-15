#!/bin/bash
set -e

INSTALL_DIR=/opt/kopia-exporter
VENV_DIR="${INSTALL_DIR}/venv"
SYMLINK=/usr/local/bin/kopia-exporter

# Create virtualenv
python3 -m venv "${VENV_DIR}"

# Install the shipped wheel. The wheel's own version does not change between releases,
# so force the reinstall of the package itself, otherwise pip keeps the old code.
"${VENV_DIR}/bin/pip" install --force-reinstall --no-deps "${INSTALL_DIR}"/kopia_exporter-*.whl
"${VENV_DIR}/bin/pip" install "${INSTALL_DIR}"/kopia_exporter-*.whl

# Create symlink
ln -sf "${VENV_DIR}/bin/kopia-exporter" "${SYMLINK}"

# Reload systemd and enable the service
systemctl daemon-reload
systemctl enable kopia-exporter.service
# prerm stops the service on upgrade too, so (re)start it here
systemctl restart kopia-exporter.service
