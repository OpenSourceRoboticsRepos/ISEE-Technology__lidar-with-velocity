# CLAUDE.md

## What this is
Implementation of "Lidar With Velocity: Correcting Moving Objects Point Cloud Distortion From Oscillating
Scanning Lidars by Fusion With Camera" (RAL 2022, arXiv 2111.09497). ROS 1 (Melodic) catkin package
`object_undistort`. For each frame it takes 6 Livox (oscillating-scan) lidar point clouds with per-point time
stamps (stored in the PCD `intensity` field), an RGB image, a label image, precomputed 2D detections (camera)
and 3D detections (lidar), plus an RTK/INS global pose. It estimates each object's velocity by fusing
(a) a point-cloud alignment/optimisation (Ceres) with (b) sparse optical flow in the camera image, tracks objects
with a Kalman filter, and undistorts each object's points with `p - v * t`.

## Build
Native: Ubuntu 18.04 + ROS Melodic, Eigen 3.3, Ceres 1.x, OpenCV 3.2, PCL 1.8; `catkin_make` in a workspace.
Note: `include/yaml-cpp/` bundles yaml-cpp 0.7.0-era headers that shadow the system ones, so the linked
libyaml-cpp must be 0.7.0 (bionic's 0.5.2 gives undefined `YAML::detail::node_data::convert_to_map`).
`libs/yaml/` is not used by CMakeLists.

## Run
Download the demo data (README link, Google Drive `data.zip`, 724 MB -> `2020-12-24-17-05-40/` with
`global_pose.yaml rgb_img/ label_img/ pcd/<frame>/<lidar>.pcd detection_2d/ detection_3d/`), set `dataset_path`
in `config/config.yaml`, then `roslaunch object_undistort start.launch` (RViz + a PCL viewer; press a key in
the PCL viewer for the next frame). Velocities are only shown as RViz text markers (km/h).

## Architecture
- `src/assignment/main.cpp` -> `assignment` (`assignment.cpp`): loads all data, per frame builds a `Frame`
  (`frame.cpp`: projection, label/bbox/3D-box alignment -> `alignedDet`) and calls `fusion_tracker::tracking`.
- `tracker.cpp`: `fusion_tracker` (Hungarian association `Hungarian.cpp`, `optical_estimator` = LK optical flow
  per object, `points_estimator`/`points_opti` = Ceres velocity optimisation, `vel_fusion` = radial/tangential
  fusion, `kfTracker` = OpenCV KF), `cloud_undistortion`.
- `config.cpp`: reads `config/config.yaml` (intrinsics/extrinsics, dataset path, optical-flow params).
- `src/main_ros.cpp` is a commented-out leftover (but compiled).

## Docker (replication)
- `Dockerfile` (ros:melodic-perception-bionic; builds yaml-cpp 0.7.0; applies `docker/apply_demo_patch.py`
  to the image copy only; catkin_make -j3). Usage in its header.
- `docker/run_demo.sh` (default CMD): Xvfb for the PCL viewer, no RViz, ROS master on 11300+ROS_DOMAIN_ID,
  auto-advance through all frames (`LWV_AUTO`), `LWV_MAX_FRAMES` to stop early, then `docker/summarize.py`
  prints speeds, extent along velocity before/after undistortion, timings and `[demo] RESULT: PASS|FAIL`.
- Demo patch: auto-advance, `[lwv] OBJ ...` per-object lines, and `LWV_FIX_UNINIT` (default 1 in the demo):
  initialises the optical-flow mean/covariance of objects with no tracked features (upstream leaves them
  uninitialised -> ~1e14 km/h velocities). `LWV_FIX_UNINIT=0` reproduces upstream behaviour.
- `docker/fetch_data.sh <dir>` downloads/extracts the demo data; `docker/demo.launch` is the headless launch.
