#!/bin/bash
# Download Saudi Arabia map and prepare OSRM data
set -e

MAP_URL="https://download.geofabrik.de/asia/saudi-arabia-latest.osm.pbf"
DATA_DIR="ops/osrm"

echo "Downloading Saudi Arabia map data..."
curl -L -o "$DATA_DIR/saudi-arabia-latest.osm.pbf" "$MAP_URL"

echo "Extracting OSRM data..."
docker run --rm -v "$(pwd)/$DATA_DIR:/data" ghcr.io/project-osrm/osrm-backend:v5.27 \
  osrm-extract -p /opt/car.lua /data/saudi-arabia-latest.osm.pbf

echo "Contracting OSRM data..."
docker run --rm -v "$(pwd)/$DATA_DIR:/data" ghcr.io/project-osrm/osrm-backend:v5.27 \
  osrm-contract /data/saudi-arabia-latest.osrm

echo "OSRM data ready at $DATA_DIR/"
