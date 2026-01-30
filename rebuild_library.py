import json

with open('library.json', encoding='utf-8') as f:
    lib = json.load(f)

# Compressed 7-layer curriculum (0-6)
new_layers = {
    # LAYER 0: Math Foundations (3)
    'trigonometry': 0,
    'linear_algebra': 0,
    'probability_basics': 0,

    # LAYER 1: Representations & Applied Math (9)
    'gaussian_distribution': 1,
    'bayes_rule': 1,
    'convolution': 1,
    'rotation_matrices': 1,
    'coordinate_systems': 1,
    'homogeneous_transforms': 1,
    'euler_angles': 1,
    'quaternions': 1,
    'degrees_of_freedom': 1,

    # LAYER 2: Kinematics (6)
    'forward_kinematics': 2,
    'dh_parameters': 2,
    'differential_kinematics': 2,
    'inverse_kinematics': 2,
    'singularities': 2,
    'holonomy': 2,

    # LAYER 3: Hardware (10)
    'actuators_overview': 3,
    'dc_motors': 3,
    'stepper_motors': 3,
    'servo_motors': 3,
    'gearing': 3,
    'sensors_overview': 3,
    'encoders': 3,
    'imu': 3,
    'distance_sensors': 3,
    'force_torque_sensors': 3,

    # LAYER 4: Motion & Forces (13)
    'locomotion_basics': 4,
    'wheel_types': 4,
    'differential_drive': 4,
    'ackermann_steering': 4,
    'omnidirectional_drive': 4,
    'odometry': 4,
    'statics': 4,
    'friction': 4,
    'grasping': 4,
    'gripper_types': 4,
    'manipulation_basics': 4,
    'peg_in_hole': 4,
    'non_prehensile': 4,

    # LAYER 5: Vision & Perception (14)
    'image_formation': 5,
    'convolution_images': 5,
    'edge_detection': 5,
    'stereo_vision': 5,
    'feature_detection': 5,
    'line_fitting': 5,
    'ransac': 5,
    'hough_transform': 5,
    'pca': 5,
    'neural_network_basics': 5,
    'backpropagation': 5,
    'cnn': 5,
    'statistical_testing': 5,
    'error_propagation': 5,

    # LAYER 6: Planning, Estimation & SLAM (19)
    'task_architectures': 6,
    'fsm': 6,
    'behavior_trees': 6,
    'path_planning_basics': 6,
    'graph_search': 6,
    'sampling_planners': 6,
    'strips_planning': 6,
    'sensor_fusion': 6,
    'bayes_filter': 6,
    'kalman_filter': 6,
    'particle_filter': 6,
    'mapping_basics': 6,
    'icp': 6,
    'octomap': 6,
    'localization_basics': 6,
    'slam_basics': 6,
    'ekf_slam': 6,
    'graph_slam': 6,
    'loop_closure': 6,
}

# Update node layers
for node in lib['graph']['nodes']:
    node['layer'] = new_layers.get(node['id'], node['layer'])

# Build NEW edges - only adjacent layers, following curriculum logic
new_edges = [
    # Layer 0 -> 1 (Math -> Representations)
    {'from': 'trigonometry', 'to': 'rotation_matrices'},
    {'from': 'trigonometry', 'to': 'coordinate_systems'},
    {'from': 'linear_algebra', 'to': 'rotation_matrices'},
    {'from': 'linear_algebra', 'to': 'homogeneous_transforms'},
    {'from': 'linear_algebra', 'to': 'quaternions'},
    {'from': 'probability_basics', 'to': 'gaussian_distribution'},
    {'from': 'probability_basics', 'to': 'bayes_rule'},
    {'from': 'linear_algebra', 'to': 'convolution'},

    # Layer 1 -> 2 (Representations -> Kinematics)
    {'from': 'rotation_matrices', 'to': 'forward_kinematics'},
    {'from': 'coordinate_systems', 'to': 'forward_kinematics'},
    {'from': 'homogeneous_transforms', 'to': 'forward_kinematics'},
    {'from': 'homogeneous_transforms', 'to': 'dh_parameters'},
    {'from': 'degrees_of_freedom', 'to': 'forward_kinematics'},
    {'from': 'degrees_of_freedom', 'to': 'differential_kinematics'},
    {'from': 'quaternions', 'to': 'forward_kinematics'},

    # Within Layer 2 (Kinematics internal)
    {'from': 'forward_kinematics', 'to': 'dh_parameters'},
    {'from': 'forward_kinematics', 'to': 'differential_kinematics'},
    {'from': 'differential_kinematics', 'to': 'inverse_kinematics'},
    {'from': 'differential_kinematics', 'to': 'singularities'},
    {'from': 'differential_kinematics', 'to': 'holonomy'},

    # Layer 2 -> 3 (Kinematics -> Hardware)
    {'from': 'forward_kinematics', 'to': 'actuators_overview'},
    {'from': 'forward_kinematics', 'to': 'sensors_overview'},
    {'from': 'differential_kinematics', 'to': 'encoders'},

    # Within Layer 3 (Hardware internal)
    {'from': 'actuators_overview', 'to': 'dc_motors'},
    {'from': 'actuators_overview', 'to': 'stepper_motors'},
    {'from': 'actuators_overview', 'to': 'servo_motors'},
    {'from': 'dc_motors', 'to': 'gearing'},
    {'from': 'sensors_overview', 'to': 'encoders'},
    {'from': 'sensors_overview', 'to': 'imu'},
    {'from': 'sensors_overview', 'to': 'distance_sensors'},
    {'from': 'sensors_overview', 'to': 'force_torque_sensors'},

    # Layer 3 -> 4 (Hardware -> Motion)
    {'from': 'dc_motors', 'to': 'locomotion_basics'},
    {'from': 'servo_motors', 'to': 'locomotion_basics'},
    {'from': 'encoders', 'to': 'odometry'},
    {'from': 'imu', 'to': 'odometry'},
    {'from': 'force_torque_sensors', 'to': 'grasping'},

    # Within Layer 4 (Motion internal)
    {'from': 'locomotion_basics', 'to': 'wheel_types'},
    {'from': 'wheel_types', 'to': 'differential_drive'},
    {'from': 'wheel_types', 'to': 'ackermann_steering'},
    {'from': 'wheel_types', 'to': 'omnidirectional_drive'},
    {'from': 'differential_drive', 'to': 'odometry'},
    {'from': 'statics', 'to': 'friction'},
    {'from': 'friction', 'to': 'grasping'},
    {'from': 'grasping', 'to': 'gripper_types'},
    {'from': 'grasping', 'to': 'manipulation_basics'},
    {'from': 'manipulation_basics', 'to': 'peg_in_hole'},
    {'from': 'manipulation_basics', 'to': 'non_prehensile'},

    # Layer 4 -> 5 (Motion -> Vision)
    {'from': 'odometry', 'to': 'error_propagation'},
    {'from': 'manipulation_basics', 'to': 'image_formation'},

    # Within Layer 5 (Vision internal)
    {'from': 'image_formation', 'to': 'convolution_images'},
    {'from': 'convolution_images', 'to': 'edge_detection'},
    {'from': 'image_formation', 'to': 'stereo_vision'},
    {'from': 'edge_detection', 'to': 'feature_detection'},
    {'from': 'feature_detection', 'to': 'line_fitting'},
    {'from': 'line_fitting', 'to': 'ransac'},
    {'from': 'feature_detection', 'to': 'hough_transform'},
    {'from': 'neural_network_basics', 'to': 'backpropagation'},
    {'from': 'backpropagation', 'to': 'cnn'},
    {'from': 'error_propagation', 'to': 'statistical_testing'},

    # Layer 5 -> 6 (Vision -> Planning/SLAM)
    {'from': 'feature_detection', 'to': 'mapping_basics'},
    {'from': 'cnn', 'to': 'task_architectures'},
    {'from': 'error_propagation', 'to': 'sensor_fusion'},
    {'from': 'stereo_vision', 'to': 'mapping_basics'},
    {'from': 'ransac', 'to': 'icp'},

    # Within Layer 6 (Planning/SLAM internal)
    {'from': 'task_architectures', 'to': 'fsm'},
    {'from': 'task_architectures', 'to': 'behavior_trees'},
    {'from': 'behavior_trees', 'to': 'path_planning_basics'},
    {'from': 'path_planning_basics', 'to': 'graph_search'},
    {'from': 'path_planning_basics', 'to': 'sampling_planners'},
    {'from': 'task_architectures', 'to': 'strips_planning'},
    {'from': 'sensor_fusion', 'to': 'bayes_filter'},
    {'from': 'bayes_filter', 'to': 'kalman_filter'},
    {'from': 'bayes_filter', 'to': 'particle_filter'},
    {'from': 'mapping_basics', 'to': 'icp'},
    {'from': 'mapping_basics', 'to': 'octomap'},
    {'from': 'particle_filter', 'to': 'localization_basics'},
    {'from': 'kalman_filter', 'to': 'localization_basics'},
    {'from': 'mapping_basics', 'to': 'localization_basics'},
    {'from': 'localization_basics', 'to': 'slam_basics'},
    {'from': 'slam_basics', 'to': 'ekf_slam'},
    {'from': 'slam_basics', 'to': 'graph_slam'},
    {'from': 'slam_basics', 'to': 'loop_closure'},
]

# Replace edges
lib['graph']['edges'] = new_edges

# Save
with open('library.json', 'w', encoding='utf-8') as f:
    json.dump(lib, f, indent=2, ensure_ascii=False)

print(f"Saved: {len(lib['graph']['nodes'])} nodes, {len(new_edges)} edges")

# Verify no layer skips > 1
node_layers = {n['id']: n['layer'] for n in lib['graph']['nodes']}
skips = []
for e in new_edges:
    f_layer = node_layers.get(e['from'], 0)
    t_layer = node_layers.get(e['to'], 0)
    gap = t_layer - f_layer
    if gap > 1:
        skips.append(f"{e['from']}(L{f_layer}) -> {e['to']}(L{t_layer}) gap={gap}")

if skips:
    print(f"\nWARNING: {len(skips)} edges skip layers:")
    for s in skips:
        print(f"  {s}")
else:
    print("\nAll edges are clean (adjacent or same layer)")

# Show layer distribution
layer_counts = {}
for node in lib['graph']['nodes']:
    l = node['layer']
    layer_counts[l] = layer_counts.get(l, 0) + 1

print("\nLayer distribution:")
for l in sorted(layer_counts.keys()):
    print(f"  Layer {l}: {layer_counts[l]} nodes")
