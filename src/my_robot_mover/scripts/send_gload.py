#!/usr/bin/env python
# -*- coding: utf-8 -*-
import rospy
import math
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from tf.transformations import euler_from_quaternion

trajectory = [
    {"position": {"x": -5.8424, "y": 21.4080}, "orientation": {"z": -0.6886, "w": 0.7251}},
    {"position": {"x": -5.8048, "y": 20.9012}, "orientation": {"z": -0.6910, "w": 0.7167}},
    {"position": {"x": -5.7225, "y": 20.6582}, "orientation": {"z": -0.7196, "w": 0.6943}},
    {"position": {"x": -5.7108, "y": 19.9220}, "orientation": {"z": -0.7123, "w": 0.7017}},
    {"position": {"x": -5.6229, "y": 18.8729}, "orientation": {"z": -0.6704, "w": 0.7419}},
    {"position": {"x": -5.5288, "y": 17.9367}, "orientation": {"z": -0.6307, "w": 0.7760}},
    {"position": {"x": -5.4236, "y": 17.4805}, "orientation": {"z": -0.9999, "w": 0.0076}},
    {"position": {"x": -6.0349, "y": 17.4868}, "orientation": {"z": -0.9998, "w": 0.0154}},
    {"position": {"x": -6.9953, "y": 17.4425}, "orientation": {"z": -0.9998, "w": -0.0186}}
]

class TrajectoryFollower:
    def __init__(self):
        rospy.init_node('trajectory_follower')
        self.cmd_pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)
        rospy.Subscriber('/odom', Odometry, self.odom_callback)
        self.rate = rospy.Rate(10)

        self.current_x = 0.0
        self.current_y = 0.0
        self.current_yaw = 0.0
        self.odom_ready = False

    def odom_callback(self, msg):
        self.current_x = msg.pose.pose.position.x
        self.current_y = msg.pose.pose.position.y
        orientation_q = msg.pose.pose.orientation
        _, _, yaw = euler_from_quaternion(
            [orientation_q.x, orientation_q.y, orientation_q.z, orientation_q.w])
        self.current_yaw = yaw
        self.odom_ready = True

    def quaternion_to_yaw(self, z, w):
        _, _, yaw = euler_from_quaternion([0, 0, z, w])
        return yaw

    def wait_for_odom(self):
        rospy.loginfo("Waiting for odom...")
        while not self.odom_ready and not rospy.is_shutdown():
            rospy.sleep(0.1)
        rospy.loginfo("Odom ready.")

    def wait_for_start_position(self, start_x, start_y, threshold=0.15):
        rospy.loginfo("Kiểm tra vị trí bắt đầu của robot...")
        while not rospy.is_shutdown():
            dist = math.sqrt((self.current_x - start_x)**2 + (self.current_y - start_y)**2)
            if dist < threshold:
                rospy.loginfo("Robot đã ở vị trí bắt đầu chính xác.")
                break
            else:
                rospy.logwarn(f"Robot chưa ở vị trí bắt đầu (cách {dist:.2f} m). Vui lòng đặt lại robot.")
            rospy.sleep(1)

    def rotate_to_angle(self, target_yaw):
        rospy.loginfo("Rotating to yaw: %.2f", target_yaw)
        move_cmd = Twist()
        max_duration = 15.0  # Giới hạn thời gian xoay
        start_time = rospy.Time.now()
        yaw_tolerance = 0.05
        rate = rospy.Rate(20)

        while not rospy.is_shutdown():
            angle_diff = target_yaw - self.current_yaw
            angle_diff = math.atan2(math.sin(angle_diff), math.cos(angle_diff))
            rospy.loginfo_throttle(1, f"Current yaw: {self.current_yaw:.3f}, Target yaw: {target_yaw:.3f}, Diff: {angle_diff:.3f}")

            if abs(angle_diff) < yaw_tolerance:
                break

            # Điều chỉnh tốc độ quay theo sai số góc
            k_ang = 1.0
            angular_speed = k_ang * angle_diff

            max_ang_speed = 0.7
            min_ang_speed = 0.1

            if abs(angular_speed) < min_ang_speed:
                angular_speed = min_ang_speed if angular_speed > 0 else -min_ang_speed
            elif abs(angular_speed) > max_ang_speed:
                angular_speed = max_ang_speed if angular_speed > 0 else -max_ang_speed

            move_cmd.linear.x = 0.0
            move_cmd.angular.z = angular_speed
            self.cmd_pub.publish(move_cmd)
            rate.sleep()

            if (rospy.Time.now() - start_time).to_sec() > max_duration:
                rospy.logwarn("Rotate timeout reached, stopping rotation.")
                break

        # Dừng robot sau khi quay
        move_cmd.angular.z = 0.0
        self.cmd_pub.publish(move_cmd)
        rospy.sleep(0.5)  # Cho robot ổn định

    def move_straight_to(self, target_x, target_y):
        rospy.loginfo("Moving to position: x=%.2f, y=%.2f", target_x, target_y)
        move_cmd = Twist()
        rate = rospy.Rate(20)

        while not rospy.is_shutdown():
            dx = target_x - self.current_x
            dy = target_y - self.current_y
            distance = math.sqrt(dx*dx + dy*dy)

            target_yaw = math.atan2(dy, dx)
            yaw_error = target_yaw - self.current_yaw
            yaw_error = math.atan2(math.sin(yaw_error), math.cos(yaw_error))

            rospy.loginfo_throttle(1, f"Distance: {distance:.3f}, Yaw error: {yaw_error:.3f}")

            if distance < 0.1:
                rospy.loginfo("Reached target position.")
                break

            if abs(yaw_error) > 0.4:
                # Chỉ quay khi lệch hướng lớn
                move_cmd.linear.x = 0.0
                k_ang = 1.0
                angular_speed = k_ang * yaw_error
                max_ang_speed = 0.7
                min_ang_speed = 0.1

                if abs(angular_speed) < min_ang_speed:
                    angular_speed = min_ang_speed if angular_speed > 0 else -min_ang_speed
                elif abs(angular_speed) > max_ang_speed:
                    angular_speed = max_ang_speed if angular_speed > 0 else -max_ang_speed

                move_cmd.angular.z = angular_speed
            else:
                # Đi thẳng với tốc độ tuyến tính, điều chỉnh góc nhỏ
                move_cmd.linear.x = 0.3
                move_cmd.angular.z = 0.5 * yaw_error

            self.cmd_pub.publish(move_cmd)
            rate.sleep()

        # Dừng robot sau khi đến điểm
        move_cmd.linear.x = 0.0
        move_cmd.angular.z = 0.0
        self.cmd_pub.publish(move_cmd)
        rospy.sleep(0.5)


    def go_to_pose(self, target):
        pos = target["position"]
        ori = target["orientation"]
        yaw = self.quaternion_to_yaw(ori["z"], ori["w"])

        self.rotate_to_angle(yaw)
        self.move_straight_to(pos["x"], pos["y"])

    def run(self):
        self.wait_for_odom()
        self.wait_for_start_position(-5.787931, 22.823603, threshold=0.15)

        rospy.loginfo("=== Đi tới các điểm ===")
        for i, pose in enumerate(trajectory):
            rospy.loginfo("[Điểm %d/%d]", i+1, len(trajectory))
            self.go_to_pose(pose)

        rospy.loginfo("=== Đến điểm cuối. Dừng 10 giây ===")
        rospy.sleep(2)

        rospy.loginfo("=== Quay lại các điểm đã đi ===")
        for i, pose in enumerate(reversed(trajectory[:-1])):
            rospy.loginfo("[Quay lại điểm %d/%d]", i+1, len(trajectory)-1)
            self.go_to_pose(pose)

        rospy.loginfo("✅ Đã quay về điểm xuất phát.")

if __name__ == '__main__':
    try:
        follower = TrajectoryFollower()
        follower.run()
    except rospy.ROSInterruptException:
        pass

