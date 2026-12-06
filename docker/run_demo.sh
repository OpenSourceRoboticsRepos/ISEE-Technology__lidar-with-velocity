#!/bin/bash
# Headless demo: runs the full pipeline (2D/3D detection alignment, optical flow,
# point-cloud velocity optimisation, KF fusion, undistortion) over the authors'
# demo sequence and summarises the per-object velocity / distortion log.
set -u
DATA=${LWV_DATA:-/data}
MAX=${LWV_MAX_FRAMES:-0}
export LWV_FIX_UNINIT=${LWV_FIX_UNINIT:-1}
echo "[demo] LWV_FIX_UNINIT=$LWV_FIX_UNINIT (1 = initialise optical-flow mean/cov of featureless objects)"
export ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-261}
export ROS_MASTER_URI=http://localhost:$((11300 + ROS_DOMAIN_ID))
source /catkin_ws/devel/setup.bash

if [ ! -f "$DATA/global_pose.yaml" ]; then
  # accept a parent folder that contains the extracted dataset
  cand=$(dirname "$(find "$DATA" -maxdepth 3 -name global_pose.yaml | head -1)" 2>/dev/null)
  [ -n "$cand" ] && [ -f "$cand/global_pose.yaml" ] && DATA=$cand
fi
[ -f "$DATA/global_pose.yaml" ] || { echo "[demo] no dataset (global_pose.yaml) under $DATA; mount it with -v <extracted data>:/data"; echo "[demo] RESULT: FAIL"; exit 1; }
echo "[demo] dataset: $DATA"

sed "s#^dataset_path:.*#dataset_path: ${DATA%/}#" /catkin_ws/src/lidar-with-velocity/config/config.yaml > /tmp/lwv_config.yaml

Xvfb :99 -screen 0 1280x1024x24 >/dev/null 2>&1 &
XPID=$!
export DISPLAY=:99 LWV_AUTO=1
[ "$MAX" -gt 0 ] && export LWV_MAX_FRAMES=$MAX
sleep 2

LOG=/tmp/lwv_run.log
start=$(date +%s.%N)
roslaunch -p $((11300 + ROS_DOMAIN_ID)) /catkin_ws/src/lidar-with-velocity/docker/demo.launch config:=/tmp/lwv_config.yaml 2>&1 | tee $LOG
end=$(date +%s.%N)
kill $XPID 2>/dev/null

python3 /catkin_ws/src/lidar-with-velocity/docker/summarize.py $LOG "$start" "$end"
