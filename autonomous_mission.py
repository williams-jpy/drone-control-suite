Missions 
from pysimverse import Drone
import time


drone = Drone()
drone.connect()
drone.take_off()

drone.set_speed(100)
drone.move_forward(50)
drone.move_left(250)
drone.move_forward(130)
drone.move_right(250)
drone.move_forward(160)
drone.move_right(250)

drone.land()
time.sleep(1)