#!/usr/bin/env bash
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt

# Tạo thư mục uploads và reports
mkdir -p backend/uploads
mkdir -p backend/reports
