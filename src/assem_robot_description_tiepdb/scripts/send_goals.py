#!/usr/bin/env python
import rospy
import math
from geometry_msgs.msg import Twist
from tf.transformations import euler_from_quaternion
import time

trajectory = [
    {"position": {"x": -5.8424, "y": 21.4080}, "orientation": {"z": -0.6886, "w": 0.7251}},
    {"position": {"x": -5.8048, "y": 20.9012}, "orientation": {"z": -0.6910, "w": 0.7167}},
    {"position": {"x": -5.7225, "y": 20.6582}, "orientation": {"z": -0.7196, "w": 0.6943}},
    {"position": {"x": -5.7108, "y": 19.9220}, "orientation": {"z": -0.7123, "w": 0.7017}},
    {"position": {"x": -5.6229, "y": 18.8729}, "orientation": {"z": -0.6704, "w": 0.7419}},
    {"position": {"x": -5.5288, "y": 17.9367}, "orientation": {"z": -0.6307, "w": 0.7760}},
    {"position": {"x": -5.4236, "y": 17.4805}, "orientation": {"z": -0.9999, "w": 0.0076}},
    {"position": {"x": -6.0349, "y": 17.4868}, "orientation": {"z": -0.9998, "w": 0.0154}},
    {"position": {"x": -6.9953, "y": 17.4425}, "orientation": {"z": -0.9998, "w": -0.0186}},
]

class TrajectoryFollower:
    def __init__(self):
        rospy.init_node('trajectory_follower')
        self.cmd_pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)
        self.rate = rospy.Rate(10)
        self.tolerance = 0.1  # meters

    def quaternion_to_yaw(self, z, w):
        _, _, yaw = euler_from_quaternion([0, 0, z, w])
        return yaw

    def go_to_point(self, target_x, target_y, target_yaw):
        move_cmd = Twist()

        # Fake current position (Giả định robot ở gần điểm trước)
        # Trong thực tế, bạn cần đọc từ tf hoặc odom
        current_x, current_y, current_yaw = 0.0, 0.0, 0.0  # hoặc lấy từ /odom

        # Tính toán góc cần xoay
        angle_diff = target_yaw - current_yaw

        # Normalize góc
        angle_diff = math.atan2(math.sin(angle_diff), math.cos(angle_diff))

        # Bước 1: Xoay tới hướng mong muốn
        move_cmd.angular.z = 0.3 if angle_diff > 0 else -0.3
        rotate_time = abs(angle_diff) / 0.3
        rospy.loginfo(f"Rotating for {rotate_time:.2f}s")
        for _ in range(int(rotate_time * 10)):
            self.cmd_pub.publish(move_cmd)
            self.rate.sleep()

        # Dừng xoay
        move_cmd.angular.z = 0.0
        self.cmd_pub.publish(move_cmd)

        # Bước 2: Di chuyển thẳng
        distance = math.sqrt((target_x - current_x)**2 + (target_y - current_y)**2)
        move_cmd.linear.x = 0.2
        move_time = distance / 0.2
        rospy.loginfo(f"Moving forward for {move_time:.2f}s")
        for _ in range(int(move_time * 10)):
            self.cmd_pub.publish(move_cmd)
            self.rate.sleep()

        # Dừng lại
        move_cmd.linear.x = 0.0
        self.cmd_pub.publish(move_cmd)
        rospy.sleep(1)

    def run(self):
        for pose in trajectory:
            pos = pose["position"]
            ori = pose["orientation"]
            yaw = self.quaternion_to_yaw(ori["z"], ori["w"])
            rospy.loginfo(f"Moving to: x={pos['x']}, y={pos['y']}, yaw={yaw:.2f}")
            self.go_to_point(pos["x"], pos["y"], yaw)

if __name__ == '__main__':
    try:
        follower = TrajectoryFollower()
        follower.run()
    except rospy.ROSInterruptException:
        pass

