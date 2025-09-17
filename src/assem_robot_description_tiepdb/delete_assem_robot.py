#!/usr/bin/env python3

import rospy
from std_srvs.srv import Empty
from gazebo_msgs.srv import DeleteModel

def delete_model():
    rospy.init_node('delete_assem_robot')

    rospy.wait_for_service('/gazebo/delete_model')
    try:
        delete_model_srv = rospy.ServiceProxy('/gazebo/delete_model', DeleteModel)
        resp = delete_model_srv('assem_robot')
        if resp.success:
            rospy.loginfo("Model 'assem_robot' deleted successfully.")
        else:
            rospy.logwarn("Failed to delete model 'assem_robot': %s", resp.status_message)
    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: %s", e)

if __name__ == '__main__':
    delete_model()

