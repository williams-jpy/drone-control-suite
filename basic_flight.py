import time
from pysimverse import Drone

drone = Drone()
drone.connect()
drone.take_off()

drone.set_speed(50)
drone.move_forward(150)
#time.sleep(2)
#drone.move_forward(30)
#time.sleep(2)

drone.move_down(20)
time.sleep(2)
drone.move_up(30)
time.sleep(2)

drone.move_left(20)
time.sleep(2)
drone.move_Right(30)
time.sleep(2)

drone.move_forward(20)
time.sleep(2)
drone.move_backward(30)
time.sleep(2)

drone.land()
time.sleep(1)

