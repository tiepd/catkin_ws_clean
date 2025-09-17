#!/usr/bin/env python3

import rospy
from geometry_msgs.msg import Twist
import time

def send_vel(pub, linear_x, angular_z, duration):
    msg = Twist()
    msg.linear.x = linear_x
    msg.angular.z = angular_z
    start_time = time.time()
    while time.time() - start_time < duration and not rospy.is_shutdown():
        pub.publish(msg)
        time.sleep(0.1)

if __name__ == '__main__':
    rospy.init_node('auto_cmd_sender')
    pub = rospy.Publisher('/cmd_vel', Twist, queue_size=10)

    rospy.loginfo("Chờ ROS master khởi động...")
    time.sleep(3)  # đợi ROS master khởi động

    while not rospy.is_shutdown():
        # Gửi s-a xen kẽ 9 lần
        for _ in range(9):
            send_vel(pub, 0.0, 0.5, 0.2)  # s (tăng góc)
            send_vel(pub, 0.0, -0.5, 0.2)  # a (giảm góc)

        rospy.sleep(10)

        # s 5 lần
        for _ in range(5):
            send_vel(pub, 0.0, 0.5, 0.2)

        rospy.sleep(3)

        # d 10 lần
        for _ in range(10):
            send_vel(pub, 0.0, -0.5, 0.2)

        rospy.sleep(12)

        # w 20 lần
        for _ in range(20):
            send_vel(pub, 0.1, 0.0, 0.2)

        # Lặp lại

