# Lidar with Velocity (RAL 2022) -- object_undistort ROS 1 package, Melodic / Ubuntu 18.04
# (the authors' tested setup: Eigen 3.3.4, Ceres 1.x, OpenCV 3.2, PCL 1.8).
#
# Build:   docker build --progress=plain -t osrr/isee-technology__lidar-with-velocity:demo .
#
# Data:    the authors' demo sequence (data.zip, 724 MB, Google Drive id 1fYQFvZhQXK_kazsPTJ1DrmPwMEdRw6qX,
#          linked from README) -- 180 frames of 6 Livox lidars + camera + RTK pose, including the
#          2D (camera) and 3D (lidar) detections, so no neural network is run. Fetch with:
#          docker/fetch_data.sh <dir>        (then <dir>/2020-12-24-17-05-40/)
#
# Run the headless demo (Xvfb for the PCL viewer, RViz omitted, frames auto-advance; CPU only):
#          docker run --rm --name osrr_lwv -e ROS_DOMAIN_ID=261 \
#              -v <dir>/2020-12-24-17-05-40:/data:ro osrr/isee-technology__lidar-with-velocity:demo
#          (-e LWV_MAX_FRAMES=20 to stop early). Ends with "[demo] RESULT: PASS|FAIL".
#
# Interactive (original behaviour, RViz + PCL viewer, "space" for next frame) on an X11 host:
#          xhost +local:docker
#          docker run --rm -it -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix -v <dir>/2020-12-24-17-05-40:/data:ro \
#              osrr/isee-technology__lidar-with-velocity:demo bash -c \
#              'sed "s#^dataset_path:.*#dataset_path: /data#" -i /catkin_ws/src/lidar-with-velocity/config/config.yaml && roslaunch object_undistort start.launch'

FROM ros:melodic-perception-bionic

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        libceres-dev libpcl-dev ros-melodic-rviz xvfb python3 git \
    && rm -rf /var/lib/apt/lists/*

# The repo bundles yaml-cpp 0.7.0-era headers in include/ (found first on the include path), but
# bionic ships libyaml-cpp 0.5 -> undefined YAML::detail::node_data symbols at link time.
# Install a matching yaml-cpp 0.7.0 shared lib into /usr/local and make sure no 0.5 -dev is present.
# (dpkg --force-depends keeps rviz & co., which only need the 0.5 runtime .so)
RUN (dpkg -r --force-depends libyaml-cpp-dev || true) \
    && git clone --depth 1 -b yaml-cpp-0.7.0 https://github.com/jbeder/yaml-cpp /tmp/yaml-cpp \
    && mkdir /tmp/yaml-cpp/build && cd /tmp/yaml-cpp/build \
    && cmake .. -DCMAKE_BUILD_TYPE=Release -DYAML_BUILD_SHARED_LIBS=ON \
         -DYAML_CPP_BUILD_TESTS=OFF -DYAML_CPP_BUILD_TOOLS=OFF -DCMAKE_INSTALL_PREFIX=/usr/local \
    && make -j3 install && ldconfig && cd / && rm -rf /tmp/yaml-cpp

COPY . /catkin_ws/src/lidar-with-velocity
# Demo-only additions (auto-advance + per-object log lines), applied to the image copy only.
RUN python3 /catkin_ws/src/lidar-with-velocity/docker/apply_demo_patch.py /catkin_ws/src/lidar-with-velocity

ARG JOBS=3
RUN . /opt/ros/melodic/setup.sh && cd /catkin_ws && catkin_make -DCMAKE_BUILD_TYPE=Release -j${JOBS}

WORKDIR /catkin_ws
CMD ["/catkin_ws/src/lidar-with-velocity/docker/run_demo.sh"]
