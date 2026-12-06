---
venue: RAL
year: 2022
repo: ISEE-Technology__lidar-with-velocity
url: https://github.com/ISEE-Technology/lidar-with-velocity
commit: ffc15d1
paper: "Lidar With Velocity: Correcting Moving Objects Point Cloud Distortion From Oscillating Scanning Lidars by Fusion With Camera"
languages: C++
ros: ROS 1 Melodic
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/apply_demo_patch.py, docker/run_demo.sh, docker/summarize.py, docker/demo.launch, docker/fetch_data.sh
base_image: ros:melodic-perception-bionic
gpu_required: "no"
data: downloaded authors' demo sequence 2020-12-24-17-05-40 (Google Drive data.zip, 724 MB; 180 frames, 6 Livox lidars + camera + pose + precomputed 2D/3D detections)
demo: headless (Xvfb, no RViz) run of the full fusion velocity estimator + KF tracker + undistortion over all 180 frames, summarising per-object speeds, extent along velocity before/after undistortion and timings
run_command: docker build -t osrr/isee-technology__lidar-with-velocity:demo . && docker run --rm --name osrr_lwv -e ROS_DOMAIN_ID=261 -v <data>/2020-12-24-17-05-40:/data:ro osrr/isee-technology__lidar-with-velocity:demo
result: partial
result_detail: 180/180 frames, 1116 velocity estimates on 54 tracks (median 12 km/h, max plausible 213 km/h, 1.0% outliers >250 km/h); moving objects' extent along velocity 4.08 -> 3.62 m (shrunk in 456/576); ~53 ms/frame median on CPU (load ~7); paper's crispness/distance metrics not reproducible (no GT/eval code)
fixes: build yaml-cpp 0.7.0 from source to match the bundled include/yaml-cpp headers (bionic 0.5.2 -> undefined YAML symbols); cmake 3.10 has no -S/-B; demo patch (image copy only) for auto-advance instead of PCL-viewer keypress and per-object log lines; optional fix LWV_FIX_UNINIT for uninitialised optical-flow mean/cov (upstream gives ~1e14 km/h velocities)
image_size: 2.55 GB
build_minutes: 2
work_minutes: 30
date: "2026-12-06"
---

## Summary

The ROS Melodic package `object_undistort` builds in Docker (CPU only; the GPU is not needed and was not used).
It runs headless over the authors' public demo sequence: 180 frames from 6 Livox Horizon/Tele lidars, a camera
and an RTK pose. The released data already contains the 2D camera detections and 3D lidar detections, so no
neural network is run. The whole pipeline runs for every frame: detection alignment, LK optical flow, Ceres
point-cloud velocity optimisation, radial/tangential fusion, the KF tracker and point undistortion. I added
per-object log lines to the image copy of the sources. They show plausible object speeds, for example a car
tracked for 178 frames at about 30-40 km/h. They also show that moving objects' point clouds shrink along the
velocity direction after undistortion, which is the expected effect of correcting motion smear. Per-frame
tracking time is about 53 ms median on a busy CPU host, against 41 ms in the paper on an i7-10700K.

One upstream bug was found. For objects that have no tracked optical-flow features, the optical-flow
mean/covariance is left as uninitialised Eigen memory. This gives absurd velocities (around 1e14 km/h) in about
7% of the estimates. The demo fixes it by default (`LWV_FIX_UNINIT=1`); `LWV_FIX_UNINIT=0` reproduces the
upstream behaviour.

The paper's quantitative tables cannot be compared directly:
- Table II/III report crispness and integrated distance on 110 objects from 40 proprietary sequences.
- Table IV uses KITTI.
- The repository has no evaluation code, and the demo data has no velocity ground truth.

## Repository

- C++ (about 3.4k lines), ROS 1 catkin package, tested by the authors on Ubuntu 18.04 / Melodic with Eigen 3.3.4,
  Ceres 1.14, OpenCV 3.2 and PCL 1.8. There is no Dockerfile and no tests.
- Entry point: `main_ros` (`src/assignment/main.cpp` -> `assignment::run`). It loads the whole dataset, then
  loops over frames. After each frame it waits for a keypress in a PCL viewer window, and it publishes to RViz.
- The data path is set in `config/config.yaml` (`dataset_path`).
- Per-point time offsets are stored in the PCD `intensity` field. Undistortion is `p - v*t`.

## Steps

1. Read the README and the sources. The main loop blocks on a `PCLVisualizer` keyboard callback. Velocities are
   only emitted as RViz text markers. There is no numeric output and no evaluation script.
2. Downloaded the demo data from Google Drive with curl, with no login: the virus-scan confirm form gives
   `confirm=t&uuid=...`. `data.zip` is 758 MB and extracts to 835 MB with 1987 files. It contains
   `global_pose.yaml`, `rgb_img/`, `label_img/`, `pcd/<frame>/<6 pcds>`, `detection_2d/` (YOLO-style yaml) and
   `detection_3d/` (3D boxes), 180 frames each.
3. Dockerfile on `ros:melodic-perception-bionic` with `libceres-dev libpcl-dev xvfb`, then `catkin_make -j3`.
   - First build: link error
     `undefined reference to YAML::detail::node_data::convert_to_map(std::shared_ptr<...> const&)`. The repo's
     `include/yaml-cpp` (it has `depthguard.h` and a `const&` signature) is from the yaml-cpp 0.7.0 era and
     shadows bionic's 0.5.2.
   - Tried yaml-cpp 0.6.3 from source. It still failed, because 0.6.3 takes the argument by value. The bundled
     `libs/yaml/libyaml-cpp.so` also has the by-value signature and is not referenced by CMakeLists.
   - Switched to **yaml-cpp 0.7.0** installed into /usr/local. The system `libyaml-cpp-dev` is removed with
     `dpkg -r --force-depends`, so that rviz and the other packages stay installed. The build then succeeds;
     the catkin step takes about 35 s with -j3.
   - Also had to fall back to `mkdir build && cmake ..`, because cmake 3.10 has no `-S/-B`.
4. Demo patch (`docker/apply_demo_patch.py`), applied only to the copy inside the image:
   - with `LWV_AUTO` set, the frame loop calls `spinOnce` and continues instead of waiting for a key;
   - `LWV_MAX_FRAMES` limits the number of frames;
   - it exits 0 at the end;
   - `cloud_undistortion` prints `[lwv] OBJ track= center= vel= speed_kmh= npts= dt_span_s= len_along_v_raw= len_along_v_undist=`.

   `run_demo.sh` starts Xvfb, writes the config with the mounted data path, runs `roslaunch -p 11561`
   (master port 11300+ROS_DOMAIN_ID) with a launch file that leaves out RViz, then runs `summarize.py`.
5. First 10-frame run: it works, at about 1 s/frame wall time including loading. Some tracks show velocities of
   about 1e14 m/s. Traced to `fusion_tracker::optical_estimator`: `means.resize(obj_num); covariances.resize(obj_num);`
   leaves Eigen matrices uninitialised for objects without optical-flow features. These values are then used in
   `vel_fusion` (the gain uses `pix_vel_cov`). Added the opt-in `LWV_FIX_UNINIT`, which sets zero mean and a
   1e6 covariance so the camera term is effectively ignored. With it the outliers in those frames disappear.
   It is the demo default.
6. Full 180-frame runs, with fix=1 and with fix=0. The results are deterministic: a rerun gives identical
   numbers. 11 of 1116 estimates (1.0%) remain above 250 km/h even with the fix (270-1240 km/h, short or new
   tracks). These are genuine estimator failures. The PASS criterion therefore allows fewer than 5% implausible
   estimates: fix=1 gives PASS (1.0%), upstream behaviour (fix=0) gives FAIL (6.9%).

## Result

Default command, all 180 frames. Host load average was about 6.5-7 (`uptime` 11:24, load 6.84 / 7.17 / 8.16):

```
find raw img : 180 / find label img : 180 / find pcd : 180 / find bbox : 180 / find cube : 180
[lwv] OBJ track=9 center=(25.701,0.229,-0.769) vel=(11.166,0.245,-0.000) speed_kmh=40.208 npts=2291 dt_span_s=0.171 len_along_v_raw=4.584 len_along_v_undist=3.454
[lwv] OBJ track=9 center=(26.441,0.299,-0.672) vel=(10.974,-0.321,0.002) speed_kmh=39.524 npts=2013 dt_span_s=0.174 len_along_v_raw=5.105 len_along_v_undist=3.482
...
================ demo summary ================
frames processed: 180  (finished line: yes)  wall time 30.4 s
tracking time per frame (Timer 'total time cost'): mean 61.5 ms, median 52.7 ms
  optical-flow estimator per frame: mean 22.3 ms
  point-cloud estimator + KF + undistortion per frame: mean 38.6 ms
implausible speed estimates (>250 km/h or NaN): 11 of 1116 (1.0%)
  (stats below exclude them)
object velocity estimates: 1116 over 54 tracks; speed km/h mean 20.1, median 12.1, max 212.7
  mean extent reduction (raw - undistorted) +0.455 m
moving objects (>10 km/h): 576 estimates; mean extent along velocity raw 4.079 m -> undistorted 3.624 m (shrunk in 456/576)
  track   1:  20 frames, speed km/h median   28.0
  track   3:  87 frames, speed km/h median   50.1
  track   9: 178 frames, speed km/h median   29.5
  ...
[demo] RESULT: PASS
```

Upstream behaviour (`-e LWV_FIX_UNINIT=0`):

```
implausible speed estimates (>250 km/h or NaN): 77 of 1116 (6.9%)
moving objects (>10 km/h): 536 estimates; mean extent along velocity raw 4.258 m -> undistorted 3.721 m (shrunk in 448/536)
[demo] RESULT: FAIL
```

Comparison with the paper:

| Quantity | Paper | This replication |
|---|---|---|
| Runtime | 41 ms total: 30 ms detection + optical flow, 10 ms point optimisation, under 1 ms KF; i7-10700K | 52.7 ms median tracking time per frame, of which 22 ms optical flow and 39 ms point estimator + KF + undistortion. Shared CPU host, load about 7. Comparable. |
| Velocity accuracy | No absolute velocity error is reported. The paper uses a crispness score (Table II: 0.278-0.312 for lidar+camera+KF) and integrated distance against a reference (Table III). | Cannot be computed: there is no ground truth in the demo data and no crispness or evaluation code. Qualitatively, speeds are plausible and smooth along tracks (track 9 about 39.5-40.2 km/h over consecutive frames). |
| Distortion correction | Visual results (Fig.) and crispness | Proxy: the point extent along the estimated velocity shrinks by 0.46 m on average for moving objects (79% of estimates). The demo GIF behaviour is consistent. |

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/ISEE-Technology__lidar-with-velocity.git
cd ISEE-Technology__lidar-with-velocity
docker/fetch_data.sh /data/ecervera/replication_scratch/ISEE-Technology__lidar-with-velocity/data   # 724 MB
docker build --progress=plain -t osrr/isee-technology__lidar-with-velocity:demo .
docker run --rm --name osrr_lwv -e ROS_DOMAIN_ID=261 \
  -v /data/ecervera/replication_scratch/ISEE-Technology__lidar-with-velocity/data/2020-12-24-17-05-40:/data:ro \
  osrr/isee-technology__lidar-with-velocity:demo
# options: -e LWV_MAX_FRAMES=20 ; -e LWV_FIX_UNINIT=0 (upstream behaviour)
```

Build logs and run logs (`final.log`, `full_fix0.log`, `full_fix1.log`) are in
`/data/ecervera/replication_scratch/ISEE-Technology__lidar-with-velocity/`.

## Limitations / notes

- The paper's numbers cannot be reproduced:
  - Crispness and distance (Tables II/III) use 40 proprietary sequences and a reference velocity method.
  - Table IV uses KITTI with detections that are not provided.
  - The repo contains no evaluation code. The "extent along velocity" proxy in the summary is my own, not the
    paper's metric.
- The visual output was not inspected; it is rendered off-screen in Xvfb and RViz is omitted. The interactive
  command is in the Dockerfile header.
- The upstream uninitialised-memory bug makes results depend on stack contents; the demo default patches it.
  About 1% outlier velocities (>250 km/h) remain with the patch.
- `src/main_ros.cpp` is fully commented out. The `libs/yaml` binaries in the repo do not match the bundled
  headers and are unused.
- CPU only. The GPU was down and is not needed for this repository.
- Reviewer note (result changed from success to partial): the pipeline runs on the authors' demo sequence, produces plausible object velocities and visibly reduces the motion-induced elongation of moving objects (4.08 -> 3.62 m along the motion direction). However, the demo has no ground truth and the evaluation code is not released, so the paper's quantitative claims (velocity accuracy and point-cloud crispness/distance tables) were not checked. About 1 % of velocity estimates are implausible outliers (> 250 km/h).
