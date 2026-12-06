#!/bin/bash
# Download + extract the authors' public demo data (Google Drive, no login; ~724 MB zip, 835 MB extracted).
set -e
OUT=${1:-./lwv_data}; mkdir -p "$OUT"; cd "$OUT"
ID=1fYQFvZhQXK_kazsPTJ1DrmPwMEdRw6qX
U="https://drive.usercontent.google.com/download?id=$ID&export=download"
UUID=$(curl -sL "$U" | grep -o 'name="uuid" value="[^"]*"' | sed 's/.*value="//;s/"//')
curl -L "$U&confirm=t&uuid=$UUID" -o data.zip
unzip -q data.zip && rm data.zip
ls -d "$PWD"/2020-12-24-17-05-40
