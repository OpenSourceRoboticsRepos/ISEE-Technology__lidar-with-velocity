#!/usr/bin/env python3
"""Applied at docker build time to the COPY of the sources inside the image
(never to the upstream checkout). Adds a headless/auto-advance mode and
per-object velocity / distortion log lines. Behaviour is unchanged unless
the environment variable LWV_AUTO is set at run time."""
import sys, pathlib

root = pathlib.Path(sys.argv[1])

def sub(path, old, new):
    p = root / path
    s = p.read_text()
    if old not in s:
        sys.exit(f"patch anchor not found in {path}: {old[:60]!r}")
    p.write_text(s.replace(old, new, 1))

# 1) auto-advance instead of waiting for a key in the PCL viewer
sub("src/assignment/assignment.cpp",
"""        loop_count++;
        while (1) 
        {""",
"""        loop_count++;
        std::cout << "[lwv] frame " << frame_idx + 1 << " done, objects=" << aligned_detection_buffer.size() << std::endl;
        if (getenv("LWV_AUTO"))
        {
            viewer_objs->spinOnce(1);
            viewer_objs->removeAllPointClouds();
            viewer_objs->removeAllShapes();
            if (getenv("LWV_MAX_FRAMES") && (int)loop_count >= atoi(getenv("LWV_MAX_FRAMES"))) break;
            continue;
        }
        while (1) 
        {""")
sub("src/assignment/assignment.cpp",
"""    }
    exit(-1);
}""",
"""    }
    std::cout << "[lwv] finished, processed frames=" << loop_count << std::endl;
    exit(getenv("LWV_AUTO") ? 0 : -1);
}""")

# 2) per-object log line: velocity + extent along motion direction before/after undistortion
sub("src/assignment/tracker.cpp",
"""	(*clouds_buffer) += prev_cloud_rgb;
	(*raw_clouds_buffer) += raw_cloud_rgb;
""",
"""	(*clouds_buffer) += prev_cloud_rgb;
	(*raw_clouds_buffer) += raw_cloud_rgb;
	{
		Eigen::Vector3d dir = vel_.normalized();
		double rmin = 1e9, rmax = -1e9, umin = 1e9, umax = -1e9, dtmin = 1e9, dtmax = -1e9;
		for (size_t i = 0; i < raw_cloud_rgb.size(); i++)
		{
			double r = dir.dot(Eigen::Vector3d(raw_cloud_rgb[i].x, raw_cloud_rgb[i].y, raw_cloud_rgb[i].z));
			double u = dir.dot(Eigen::Vector3d(prev_cloud_rgb[i].x, prev_cloud_rgb[i].y, prev_cloud_rgb[i].z));
			double t = detection_in.cloud_.points[i].intensity;
			rmin = std::min(rmin, r); rmax = std::max(rmax, r);
			umin = std::min(umin, u); umax = std::max(umax, u);
			dtmin = std::min(dtmin, t); dtmax = std::max(dtmax, t);
		}
		std::cout << std::fixed << std::setprecision(3)
			<< "[lwv] OBJ track=" << track_id
			<< " center=(" << target_centroid[0] << "," << target_centroid[1] << "," << target_centroid[2] << ")"
			<< " vel=(" << vel_[0] << "," << vel_[1] << "," << vel_[2] << ")"
			<< " speed_kmh=" << vel_.norm() * 3.6
			<< " npts=" << raw_cloud_rgb.size()
			<< " dt_span_s=" << (raw_cloud_rgb.size() ? dtmax - dtmin : 0.0)
			<< " len_along_v_raw=" << (raw_cloud_rgb.size() ? rmax - rmin : 0.0)
			<< " len_along_v_undist=" << (raw_cloud_rgb.size() ? umax - umin : 0.0)
			<< std::endl;
		std::cout.unsetf(std::ios_base::floatfield);
	}
""")
# 3) optional fix (LWV_FIX_UNINIT=1): objects without optical-flow features keep
#    default-constructed (uninitialised) Eigen mean/covariance -> garbage velocities.
#    Initialise them to zero mean / huge covariance (= camera term ignored).
sub("src/assignment/tracker.cpp",
"""	means.resize(obj_num);
	covariances.resize(obj_num);""",
"""	means.resize(obj_num);
	covariances.resize(obj_num);
	if (getenv("LWV_FIX_UNINIT") && atoi(getenv("LWV_FIX_UNINIT")))
	{
		for (size_t k = 0; k < (size_t)obj_num; k++)
		{
			means[k].setZero();
			covariances[k] = Eigen::Matrix2d::Identity() * 1e6;
		}
	}""")

p = root / "src/assignment/tracker.cpp"
s = p.read_text()
if "#include <iomanip>" not in s:
    p.write_text("#include <iomanip>\n" + s)
print("demo patch applied")
