# LAG
# NO. OF VEHICLES IN SIGNAL CLASS
# stops not used
# DISTRIBUTION
# BUS TOUCHING ON TURNS
# Distribution using python class

# *** IMAGE XY COOD IS TOP LEFT
import random
import math
import time
import threading
# from vehicle_detection import detection
import pygame
import sys
import os
from typing import Dict

try:
    from detector import start_detection, stop_detection, get_counts
    USE_CAMERA_DETECTION = True
except Exception:
    USE_CAMERA_DETECTION = False

# options={
#    'model':'./cfg/yolo.cfg',     #specifying the path of model
#    'load':'./bin/yolov2.weights',   #weights
#    'threshold':0.3     #minimum confidence factor to create a box, greater than 0.3 good
# }

# tfnet=TFNet(options)    #READ ABOUT TFNET

# Default values of signal times
defaultRed = 150
defaultYellow = 5
defaultGreen = 20
# Minimum green disabled (allow low-density quick clears)
defaultMinimum = 5
defaultMaximum = 60

signals = []
noOfSignals = 4
simTime = 300       # change this to change time of simulation
timeElapsed = 0

currentGreen = 0   # Indicates which signal is green
nextGreen = (currentGreen+1)%noOfSignals
currentYellow = 0   # Indicates whether yellow signal is on or off 

# Emergency preemption state
emergencyRequested = 0
emergencyTarget = None  # 0:right, 1:down, 2:left, 3:up
ambulanceActiveDirection = None  # which approach has active ambulance priority

# Average times for vehicles to pass the intersection
carTime = 2
bikeTime = 1
rickshawTime = 2.25 
busTime = 2.5
truckTime = 2.5

# Count of cars at a traffic signal
noOfCars = 0
noOfBikes = 0
noOfBuses =0
noOfTrucks = 0
noOfRickshaws = 0
noOfLanes = 2

# Red signal time at which cars will be detected at a signal
detectionTime = 5

speeds = {'car':2.25, 'bus':1.8, 'truck':1.8, 'rickshaw':2, 'bike':2.5, 'ambulance':3.0}  # average speeds of vehicles

# Coordinates of start
x = {'right':[0,0,0], 'down':[755,727,697], 'left':[1400,1400,1400], 'up':[602,627,657]}    
y = {'right':[348,370,398], 'down':[0,0,0], 'left':[498,466,436], 'up':[800,800,800]}

# Preserve lane anchor baselines for UI overlays (x/y mutate during spawning)
x_base = {d: list(vals) for d, vals in x.items()}
y_base = {d: list(vals) for d, vals in y.items()}

vehicles = {'right': {0:[], 1:[], 2:[], 'crossed':0}, 'down': {0:[], 1:[], 2:[], 'crossed':0}, 'left': {0:[], 1:[], 2:[], 'crossed':0}, 'up': {0:[], 1:[], 2:[], 'crossed':0}}
vehicleTypes = {0:'car', 1:'bus', 2:'truck', 3:'rickshaw', 4:'bike'}
directionNumbers = {0:'right', 1:'down', 2:'left', 3:'up'}

# Coordinates of signal image, timer, and vehicle count
signalCoods = [(530,230),(810,230),(810,570),(530,570)]
signalTimerCoods = [(530,210),(810,210),(810,550),(530,550)]
vehicleCountCoods = [(480,210),(880,210),(880,550),(480,550)]
vehicleCountTexts = ["0", "0", "0", "0"]

# Coordinates of stop lines
stopLines = {'right': 590, 'down': 330, 'left': 800, 'up': 535}
defaultStop = {'right': 580, 'down': 320, 'left': 810, 'up': 545}
stops = {'right': [580,580,580], 'down': [320,320,320], 'left': [810,810,810], 'up': [545,545,545]}

mid = {'right': {'x':705, 'y':445}, 'down': {'x':695, 'y':450}, 'left': {'x':695, 'y':425}, 'up': {'x':695, 'y':400}}
rotationAngle = 3

# Approximate intersection bounding box (for collision clearance checks)
intersectionBox = {'x1': 620, 'y1': 360, 'x2': 780, 'y2': 520}

# Gap between vehicles
gap = 15    # stopping gap
gap2 = 15   # moving gap

pygame.init()
simulation = pygame.sprite.Group()

class TrafficSignal:
    def __init__(self, red, yellow, green, minimum, maximum):
        self.red = red
        self.yellow = yellow
        self.green = green
        self.minimum = minimum
        self.maximum = maximum
        self.signalText = "30"
        self.totalGreenTime = 0
        
class Vehicle(pygame.sprite.Sprite):
    def __init__(self, lane, vehicleClass, direction_number, direction, will_turn):
        pygame.sprite.Sprite.__init__(self)
        self.lane = lane
        self.vehicleClass = vehicleClass
        self.speed = speeds[vehicleClass]
        self.direction_number = direction_number
        self.direction = direction
        self.x = x[direction][lane]
        self.y = y[direction][lane]
        self.crossed = 0
        self.willTurn = will_turn
        self.turned = 0
        self.rotateAngle = 0
        self.holdUntil = None  # optional timestamp to delay movement (ambulance staging)
        vehicles[direction][lane].append(self)
        # self.stop = stops[direction][lane]
        self.index = len(vehicles[direction][lane]) - 1
        path = "images/" + direction + "/" + vehicleClass + ".png"
        self.originalImage = pygame.image.load(path)
        self.currentImage = pygame.image.load(path)

    
        if(direction=='right'):
            if(len(vehicles[direction][lane])>1 and vehicles[direction][lane][self.index-1].crossed==0):    # if more than 1 vehicle in the lane of vehicle before it has crossed stop line
                self.stop = vehicles[direction][lane][self.index-1].stop - vehicles[direction][lane][self.index-1].currentImage.get_rect().width - gap         # setting stop coordinate as: stop coordinate of next vehicle - width of next vehicle - gap
            else:
                self.stop = defaultStop[direction]
            # Set new starting and stopping coordinate
            temp = self.currentImage.get_rect().width + gap    
            x[direction][lane] -= temp
            stops[direction][lane] -= temp
        elif(direction=='left'):
            if(len(vehicles[direction][lane])>1 and vehicles[direction][lane][self.index-1].crossed==0):
                self.stop = vehicles[direction][lane][self.index-1].stop + vehicles[direction][lane][self.index-1].currentImage.get_rect().width + gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().width + gap
            x[direction][lane] += temp
            stops[direction][lane] += temp
        elif(direction=='down'):
            if(len(vehicles[direction][lane])>1 and vehicles[direction][lane][self.index-1].crossed==0):
                self.stop = vehicles[direction][lane][self.index-1].stop - vehicles[direction][lane][self.index-1].currentImage.get_rect().height - gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().height + gap
            y[direction][lane] -= temp
            stops[direction][lane] -= temp
        elif(direction=='up'):
            if(len(vehicles[direction][lane])>1 and vehicles[direction][lane][self.index-1].crossed==0):
                self.stop = vehicles[direction][lane][self.index-1].stop + vehicles[direction][lane][self.index-1].currentImage.get_rect().height + gap
            else:
                self.stop = defaultStop[direction]
            temp = self.currentImage.get_rect().height + gap
            y[direction][lane] += temp
            stops[direction][lane] += temp
        simulation.add(self)

    def render(self, screen):
        screen.blit(self.currentImage, (self.x, self.y))

    def move(self):
        # If an ambulance is active, allow other directions to move normally EXCEPT do not allow them to cross the stop line into the intersection.
        if getattr(self, 'vehicleClass', None) != 'ambulance' and ambulanceActiveDirection is not None and self.direction_number != ambulanceActiveDirection:
            if not is_vehicle_in_intersection(self) and is_about_to_cross_stopline(self):
                return
        # Emergency vehicle: move regardless of signals/spacing
        if self.vehicleClass == 'ambulance':
            if(self.direction=='right'):
                if(self.crossed==0 and self.x+self.currentImage.get_rect().width>stopLines[self.direction]):
                    self.crossed = 1
                    vehicles[self.direction]['crossed'] += 1
                self.x += self.speed
            elif(self.direction=='down'):
                if(self.crossed==0 and self.y+self.currentImage.get_rect().height>stopLines[self.direction]):
                    self.crossed = 1
                    vehicles[self.direction]['crossed'] += 1
                self.y += self.speed
            elif(self.direction=='left'):
                if(self.crossed==0 and self.x<stopLines[self.direction]):
                    self.crossed = 1
                    vehicles[self.direction]['crossed'] += 1
                self.x -= self.speed
            elif(self.direction=='up'):
                if(self.crossed==0 and self.y<stopLines[self.direction]):
                    self.crossed = 1
                    vehicles[self.direction]['crossed'] += 1
                self.y -= self.speed
            return

        if(self.direction=='right'):
            if(self.crossed==0 and self.x+self.currentImage.get_rect().width>stopLines[self.direction]):   # if the image has crossed stop line now
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.x+self.currentImage.get_rect().width<mid[self.direction]['x']):
                    if((self.x+self.currentImage.get_rect().width<=self.stop or (currentGreen==0 and currentYellow==0) or self.crossed==1) and (self.index==0 or self.x+self.currentImage.get_rect().width<(vehicles[self.direction][self.lane][self.index-1].x - gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):                
                        self.x += self.speed
                else:   
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x += 2
                        self.y += 1.8
                        if(self.rotateAngle==90):
                            self.turned = 1
                            # path = "images/" + directionNumbers[((self.direction_number+1)%noOfSignals)] + "/" + self.vehicleClass + ".png"
                            # self.x = mid[self.direction]['x']
                            # self.y = mid[self.direction]['y']
                            # self.image = pygame.image.load(path)
                    else:
                        if(self.index==0 or self.y+self.currentImage.get_rect().height<(vehicles[self.direction][self.lane][self.index-1].y - gap2) or self.x+self.currentImage.get_rect().width<(vehicles[self.direction][self.lane][self.index-1].x - gap2)):
                            self.y += self.speed
            else: 
                if((self.x+self.currentImage.get_rect().width<=self.stop or self.crossed == 1 or (currentGreen==0 and currentYellow==0)) and (self.index==0 or self.x+self.currentImage.get_rect().width<(vehicles[self.direction][self.lane][self.index-1].x - gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                # (if the image has not reached its stop coordinate or has crossed stop line or has green signal) and (it is either the first vehicle in that lane or it is has enough gap to the next vehicle in that lane)
                    self.x += self.speed  # move the vehicle



        elif(self.direction=='down'):
            if(self.crossed==0 and self.y+self.currentImage.get_rect().height>stopLines[self.direction]):
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.y+self.currentImage.get_rect().height<mid[self.direction]['y']):
                    if((self.y+self.currentImage.get_rect().height<=self.stop or (currentGreen==1 and currentYellow==0) or self.crossed==1) and (self.index==0 or self.y+self.currentImage.get_rect().height<(vehicles[self.direction][self.lane][self.index-1].y - gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):                
                        self.y += self.speed
                else:   
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x -= 2.5
                        self.y += 2
                        if(self.rotateAngle==90):
                            self.turned = 1
                    else:
                        if(self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2) or self.y<(vehicles[self.direction][self.lane][self.index-1].y - gap2)):
                            self.x -= self.speed
            else: 
                if((self.y+self.currentImage.get_rect().height<=self.stop or self.crossed == 1 or (currentGreen==1 and currentYellow==0)) and (self.index==0 or self.y+self.currentImage.get_rect().height<(vehicles[self.direction][self.lane][self.index-1].y - gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                    self.y += self.speed
            
        elif(self.direction=='left'):
            if(self.crossed==0 and self.x<stopLines[self.direction]):
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.x>mid[self.direction]['x']):
                    if((self.x>=self.stop or (currentGreen==2 and currentYellow==0) or self.crossed==1) and (self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):                
                        self.x -= self.speed
                else: 
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x -= 1.8
                        self.y -= 2.5
                        if(self.rotateAngle==90):
                            self.turned = 1
                            # path = "images/" + directionNumbers[((self.direction_number+1)%noOfSignals)] + "/" + self.vehicleClass + ".png"
                            # self.x = mid[self.direction]['x']
                            # self.y = mid[self.direction]['y']
                            # self.currentImage = pygame.image.load(path)
                    else:
                        if(self.index==0 or self.y>(vehicles[self.direction][self.lane][self.index-1].y + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().height +  gap2) or self.x>(vehicles[self.direction][self.lane][self.index-1].x + gap2)):
                            self.y -= self.speed
            else: 
                if((self.x>=self.stop or self.crossed == 1 or (currentGreen==2 and currentYellow==0)) and (self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                # (if the image has not reached its stop coordinate or has crossed stop line or has green signal) and (it is either the first vehicle in that lane or it is has enough gap to the next vehicle in that lane)
                    self.x -= self.speed  # move the vehicle    
            # if((self.x>=self.stop or self.crossed == 1 or (currentGreen==2 and currentYellow==0)) and (self.index==0 or self.x>(vehicles[self.direction][self.lane][self.index-1].x + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width + gap2))):                
            #     self.x -= self.speed
        elif(self.direction=='up'):
            if(self.crossed==0 and self.y<stopLines[self.direction]):
                self.crossed = 1
                vehicles[self.direction]['crossed'] += 1
            if(self.willTurn==1):
                if(self.crossed==0 or self.y>mid[self.direction]['y']):
                    if((self.y>=self.stop or (currentGreen==3 and currentYellow==0) or self.crossed == 1) and (self.index==0 or self.y>(vehicles[self.direction][self.lane][self.index-1].y + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().height +  gap2) or vehicles[self.direction][self.lane][self.index-1].turned==1)):
                        self.y -= self.speed
                else:   
                    if(self.turned==0):
                        self.rotateAngle += rotationAngle
                        self.currentImage = pygame.transform.rotate(self.originalImage, -self.rotateAngle)
                        self.x += 1
                        self.y -= 1
                        if(self.rotateAngle==90):
                            self.turned = 1
                    else:
                        if(self.index==0 or self.x<(vehicles[self.direction][self.lane][self.index-1].x - vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().width - gap2) or self.y>(vehicles[self.direction][self.lane][self.index-1].y + gap2)):
                            self.x += self.speed
            else: 
                if((self.y>=self.stop or self.crossed == 1 or (currentGreen==3 and currentYellow==0)) and (self.index==0 or self.y>(vehicles[self.direction][self.lane][self.index-1].y + vehicles[self.direction][self.lane][self.index-1].currentImage.get_rect().height + gap2) or (vehicles[self.direction][self.lane][self.index-1].turned==1))):                
                    self.y -= self.speed

# Initialization of signals with default values
def initialize():
    ts1 = TrafficSignal(0, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts1)
    ts2 = TrafficSignal(ts1.red+ts1.yellow+ts1.green, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts2)
    ts3 = TrafficSignal(defaultRed, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts3)
    ts4 = TrafficSignal(defaultRed, defaultYellow, defaultGreen, defaultMinimum, defaultMaximum)
    signals.append(ts4)
    repeat()

def is_vehicle_in_intersection(v):
    try:
        w = v.currentImage.get_rect().width
        h = v.currentImage.get_rect().height
        cx = v.x + w/2
        cy = v.y + h/2
        return (intersectionBox['x1'] <= cx <= intersectionBox['x2'] and intersectionBox['y1'] <= cy <= intersectionBox['y2'])
    except Exception:
        return False

def is_intersection_clear():
    # True if no non-ambulance vehicle is inside the intersection box
    for v in simulation:
        if getattr(v, 'vehicleClass', None) != 'ambulance' and is_vehicle_in_intersection(v):
            return False
    return True

def is_vehicle_past_intersection(v):
    try:
        rect = v.currentImage.get_rect()
        if v.direction == 'right':
            return (v.x > intersectionBox['x2'])
        if v.direction == 'down':
            return (v.y > intersectionBox['y2'])
        if v.direction == 'left':
            return (v.x + rect.width < intersectionBox['x1'])
        if v.direction == 'up':
            return (v.y + rect.height < intersectionBox['y1'])
        return False
    except Exception:
        return False

def update_ambulance_priority_state():
    global ambulanceActiveDirection
    if ambulanceActiveDirection is None:
        return
    # If no ambulance remains near/in the intersection for that direction, release priority
    active_found = False
    for v in simulation:
        if getattr(v, 'vehicleClass', None) == 'ambulance' and v.direction_number == ambulanceActiveDirection:
            if not is_vehicle_past_intersection(v):
                active_found = True
                break
    if not active_found:
        ambulanceActiveDirection = None
        # When ambulance clears, if current was held, allow normal countdown to resume next tick
        # No special action needed; updateValues will resume decrementing

def is_about_to_cross_stopline(v):
    try:
        rect = v.currentImage.get_rect()
        if v.direction == 'right':
            edge = v.x + rect.width
            return edge <= stopLines['right'] and (edge + v.speed) > stopLines['right'] - 1
        if v.direction == 'down':
            edge = v.y + rect.height
            return edge <= stopLines['down'] and (edge + v.speed) > stopLines['down'] - 1
        if v.direction == 'left':
            edge = v.x
            return edge >= stopLines['left'] and (edge - v.speed) < stopLines['left'] + 1
        if v.direction == 'up':
            edge = v.y
            return edge >= stopLines['up'] and (edge - v.speed) < stopLines['up'] + 1
        return False
    except Exception:
        return False

# Compute current (not yet crossed) vehicle counts per lane for all directions
def get_current_lane_counts():
    lane_counts = {d: [0, 0, 0] for d in directionNumbers.values()}
    try:
        for d in directionNumbers.values():
            for lane_index in range(0, 3):
                count = 0
                for veh in vehicles[d][lane_index]:
                    if getattr(veh, 'crossed', 0) == 0:
                        count += 1
                lane_counts[d][lane_index] = count
    except Exception:
        pass
    return lane_counts

# Render per-lane counts near each approach's stopline
def render_lane_counts(screen, font):
    white = (255, 255, 255)
    black = (0, 0, 0)
    counts = get_current_lane_counts()
    
    # Place per-lane counters in HUD panels next to overall counts (outside roadway)
    # Order: 0:right, 1:down, 2:left, 3:up
    approach_dirs = [directionNumbers[i] for i in range(0, noOfSignals)]
    for i, dir_name in enumerate(approach_dirs):
        base_x, base_y = vehicleCountCoods[i]
        # Label and separator to distinguish from total crossed count
        label_pos = (base_x, base_y + 18)
        label = font.render("Now", True, black, white)
        screen.blit(label, label_pos)
        try:
            import pygame as _pg
            _pg.draw.line(screen, black, (base_x, base_y + 36), (base_x + 36, base_y + 36), 1)
        except Exception:
            pass
        # Stack three small numbers vertically below the separator
        for lane_idx in range(0, 3):
            pos = (base_x, base_y + 40 + lane_idx * 18)
            txt = font.render(str(counts[dir_name][lane_idx]), True, black, white)
            screen.blit(txt, pos)
# Spawn an ambulance sprite into the given approach (0-3)
def spawn_ambulance(direction_number):
    try:
        lane_number = 1  # use a regular lane (not bike lane)
        will_turn = 0
        direction = directionNumbers[direction_number]
        # Spawn behind the current queue using the standard Vehicle placement logic
        amb = Vehicle(lane_number, 'ambulance', direction_number, direction, will_turn)
        # No initial pause; start moving immediately
        # Mark ambulance priority for this direction
        global ambulanceActiveDirection
        ambulanceActiveDirection = direction_number
        print("Ambulance spawned on:", direction)
    except Exception as e:
        print("Failed to spawn ambulance:", e)


# Request emergency green for a given approach (0-3)
def request_emergency(direction_number):
    global emergencyRequested, emergencyTarget
    if direction_number < 0 or direction_number >= noOfSignals:
        return
    emergencyRequested = 1
    emergencyTarget = direction_number
    print("EMERGENCY requested for:", directionNumbers[direction_number])

# Set time according to formula
def setTime():
    global noOfCars, noOfBikes, noOfBuses, noOfTrucks, noOfRickshaws, noOfLanes
    global carTime, busTime, truckTime, rickshawTime, bikeTime
    # Optional audible cue; comment out if unsupported
    # os.system("say detecting vehicles, "+directionNumbers[(currentGreen+1)%noOfSignals])
    # If camera detection is enabled, pull counts from detector
    if USE_CAMERA_DETECTION:
        try:
            counts_per_approach: Dict[int, Dict[str, int]] = get_counts()
            nxt = (currentGreen+1) % noOfSignals
            cp = counts_per_approach.get(nxt, {})
            noOfCars = int(cp.get('car', 0))
            noOfBuses = int(cp.get('bus', 0))
            noOfTrucks = int(cp.get('truck', 0))
            noOfRickshaws = int(cp.get('rickshaw', 0))
            noOfBikes = int(cp.get('bike', 0))
        except Exception:
            # Fallback to simulated queue counts below
            noOfCars, noOfBuses, noOfTrucks, noOfRickshaws, noOfBikes = 0,0,0,0,0
#    greenTime = math.ceil(((noOfCars*carTime) + (noOfRickshaws*rickshawTime) + (noOfBuses*busTime) + (noOfBikes*bikeTime))/(noOfLanes+1))
#    if(greenTime<defaultMinimum):
#       greenTime = defaultMinimum
#    elif(greenTime>defaultMaximum):
#       greenTime = defaultMaximum
    # greenTime = len(vehicles[currentGreen][0])+len(vehicles[currentGreen][1])+len(vehicles[currentGreen][2])
    # noOfVehicles = len(vehicles[directionNumbers[nextGreen]][1])+len(vehicles[directionNumbers[nextGreen]][2])-vehicles[directionNumbers[nextGreen]]['crossed']
    # print("no. of vehicles = ",noOfVehicles)
    noOfCars, noOfBuses, noOfTrucks, noOfRickshaws, noOfBikes = 0,0,0,0,0
    for j in range(len(vehicles[directionNumbers[nextGreen]][0])):
        vehicle = vehicles[directionNumbers[nextGreen]][0][j]
        if(vehicle.crossed==0):
            vclass = vehicle.vehicleClass
            # print(vclass)
            noOfBikes += 1
    for i in range(1,3):
        for j in range(len(vehicles[directionNumbers[nextGreen]][i])):
            vehicle = vehicles[directionNumbers[nextGreen]][i][j]
            if(vehicle.crossed==0):
                vclass = vehicle.vehicleClass
                # print(vclass)
                if(vclass=='car'):
                    noOfCars += 1
                elif(vclass=='bus'):
                    noOfBuses += 1
                elif(vclass=='truck'):
                    noOfTrucks += 1
                elif(vclass=='rickshaw'):
                    noOfRickshaws += 1
    # print(noOfCars)
    greenTime = math.ceil(((noOfCars*carTime) + (noOfRickshaws*rickshawTime) + (noOfBuses*busTime) + (noOfTrucks*truckTime)+ (noOfBikes*bikeTime))/(noOfLanes+1))
    # greenTime = math.ceil((noOfVehicles)/noOfLanes) 
    print('Green Time: ',greenTime)
    # Clamp by min and max
    if(greenTime<defaultMinimum):
        greenTime = defaultMinimum
    elif(greenTime>defaultMaximum):
        greenTime = defaultMaximum
    # greenTime = random.randint(15,50)
    signals[(currentGreen+1)%(noOfSignals)].green = greenTime
   
def repeat():
    global currentGreen, currentYellow, nextGreen, emergencyRequested, emergencyTarget
    while(signals[currentGreen].green>0):   # while the timer of current green signal is not zero
        printStatus()
        updateValues()
        # If ambulance is active and not on current green, force switch to it immediately
        if ambulanceActiveDirection is not None and currentGreen != ambulanceActiveDirection:
            signals[currentGreen].green = 0
            nextGreen = ambulanceActiveDirection
        if(signals[(currentGreen+1)%(noOfSignals)].red==detectionTime):    # set time of next green signal 
            thread = threading.Thread(name="detection",target=setTime, args=())
            thread.daemon = True
            thread.start()
            # setTime()
        # Emergency handling: force end of current green and jump next to target
        if(emergencyRequested==1 and emergencyTarget is not None and currentGreen!=emergencyTarget):
            signals[currentGreen].green = 0
            nextGreen = emergencyTarget
        time.sleep(1)
    currentYellow = 1   # set yellow signal on
    vehicleCountTexts[currentGreen] = "0"
    # reset stop coordinates of lanes and vehicles 
    for i in range(0,3):
        stops[directionNumbers[currentGreen]][i] = defaultStop[directionNumbers[currentGreen]]
        for vehicle in vehicles[directionNumbers[currentGreen]][i]:
            vehicle.stop = defaultStop[directionNumbers[currentGreen]]
    while(signals[currentGreen].yellow>0):  # while the timer of current yellow signal is not zero
        printStatus()
        updateValues()
        # If emergency is active, skip yellow to switch faster
        if(emergencyRequested==1 and emergencyTarget is not None and currentGreen!=emergencyTarget):
            signals[currentGreen].yellow = 0
            break
        time.sleep(1)
    currentYellow = 0   # set yellow signal off

    # reset all signal times of current signal to default times
    signals[currentGreen].green = defaultGreen
    signals[currentGreen].yellow = defaultYellow
    signals[currentGreen].red = defaultRed
       
    currentGreen = nextGreen # set next signal as green signal
    # If ambulance priority is active and we are now on its approach, hold green until it passes
    if ambulanceActiveDirection is not None and currentGreen == ambulanceActiveDirection:
        # Keep nextGreen scheduled normally; the green will be held via updateValues until ambulance clears
        pass
    # If emergency is active and we just served the target, clear manual emergency state
    if(emergencyRequested==1 and emergencyTarget is not None and currentGreen==emergencyTarget):
        emergencyRequested = 0
        emergencyTarget = None
    
    nextGreen = (currentGreen+1)%noOfSignals    # set next green signal (normal case)
    signals[nextGreen].red = max(0, signals[currentGreen].yellow + signals[currentGreen].green)    # set the red time of next to next signal as (yellow time + green time) of next signal
    repeat()     

# Print the signal timers on cmd
def printStatus():                                                                                           
	for i in range(0, noOfSignals):
		if(i==currentGreen):
			if(currentYellow==0):
				print(" GREEN TS",i+1,"-> r:",signals[i].red," y:",signals[i].yellow," g:",signals[i].green)
			else:
				print("YELLOW TS",i+1,"-> r:",signals[i].red," y:",signals[i].yellow," g:",signals[i].green)
		else:
			print("   RED TS",i+1,"-> r:",signals[i].red," y:",signals[i].yellow," g:",signals[i].green)
	print()

# Update values of the signal timers after every second
def updateValues():
    for i in range(0, noOfSignals):
        if(i==currentGreen):
            if(currentYellow==0):
                if signals[i].green > 0:
                    signals[i].green -= 1
                    signals[i].totalGreenTime += 1
                if signals[i].green < 0:
                    signals[i].green = 0
            else:
                if signals[i].yellow > 0:
                    signals[i].yellow -= 1
                if signals[i].yellow < 0:
                    signals[i].yellow = 0
        else:
            if signals[i].red > 0:
                signals[i].red -= 1
            if signals[i].red < 0:
                signals[i].red = 0

# Generating vehicles in the simulation
def generateVehicles():
    while(True):
        vehicle_type = random.randint(0,4)
        if(vehicle_type==4):
            lane_number = 0
        else:
            lane_number = random.randint(0,1) + 1
        will_turn = 0
        if(lane_number==2):
            temp = random.randint(0,4)
            if(temp<=2):
                will_turn = 1
            elif(temp>2):
                will_turn = 0
        temp = random.randint(0,999)
        direction_number = 0
        a = [400,800,900,1000]
        if(temp<a[0]):
            direction_number = 0
        elif(temp<a[1]):
            direction_number = 1
        elif(temp<a[2]):
            direction_number = 2
        elif(temp<a[3]):
            direction_number = 3
        Vehicle(lane_number, vehicleTypes[vehicle_type], direction_number, directionNumbers[direction_number], will_turn)
        time.sleep(0.75)

def simulationTime():
    global timeElapsed, simTime
    while(True):
        timeElapsed += 1
        time.sleep(1)
        if(timeElapsed==simTime):
            totalVehicles = 0
            print('Lane-wise Vehicle Counts')
            for i in range(noOfSignals):
                print('Lane',i+1,':',vehicles[directionNumbers[i]]['crossed'])
                totalVehicles += vehicles[directionNumbers[i]]['crossed']
            print('Total vehicles passed: ',totalVehicles)
            print('Total time passed: ',timeElapsed)
            print('No. of vehicles passed per unit time: ',(float(totalVehicles)/float(timeElapsed)))
            os._exit(1)
    

class Main:
    thread4 = threading.Thread(name="simulationTime",target=simulationTime, args=()) 
    thread4.daemon = True
    thread4.start()

    thread2 = threading.Thread(name="initialization",target=initialize, args=())    # initialization
    thread2.daemon = True
    thread2.start()

    # Colours 
    black = (0, 0, 0)
    white = (255, 255, 255)

    # Screensize 
    screenWidth = 1400
    screenHeight = 800
    screenSize = (screenWidth, screenHeight)

    # Setting background image i.e. image of intersection
    background = pygame.image.load('images/mod_int.png')

    screen = pygame.display.set_mode(screenSize)
    pygame.display.set_caption("SIMULATION")

    # Loading signal images and font
    redSignal = pygame.image.load('images/signals/red.png')
    yellowSignal = pygame.image.load('images/signals/yellow.png')
    greenSignal = pygame.image.load('images/signals/green.png')
    font = pygame.font.Font(None, 30)

    thread3 = threading.Thread(name="generateVehicles",target=generateVehicles, args=())    # Generating vehicles
    thread3.daemon = True
    thread3.start()

    # Start optional camera detection in background
    if USE_CAMERA_DETECTION:
        start_detection(source=0)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if USE_CAMERA_DETECTION:
                    stop_detection()
                sys.exit()
            # Demo keys: press 1-4 to request emergency for approaches 1-4
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    request_emergency(0)
                    spawn_ambulance(0)
                elif event.key == pygame.K_2:
                    request_emergency(1)
                    spawn_ambulance(1)
                elif event.key == pygame.K_3:
                    request_emergency(2)
                    spawn_ambulance(2)
                elif event.key == pygame.K_4:
                    request_emergency(3)
                    spawn_ambulance(3)

        screen.blit(background,(0,0))   # display background in simulation
        for i in range(0,noOfSignals):  # display signal and set timer according to current status: green, yello, or red
            if(i==currentGreen):
                if(currentYellow==1):
                    if(signals[i].yellow==0):
                        signals[i].signalText = "STOP"
                    else:
                        signals[i].signalText = signals[i].yellow
                    screen.blit(yellowSignal, signalCoods[i])
                else:
                    if(signals[i].green==0):
                        signals[i].signalText = "SLOW"
                    else:
                        signals[i].signalText = signals[i].green
                    screen.blit(greenSignal, signalCoods[i])
            else:
                if(signals[i].red<=10):
                    if(signals[i].red==0):
                        signals[i].signalText = "GO"
                    else:
                        signals[i].signalText = signals[i].red
                else:
                    signals[i].signalText = "---"
                screen.blit(redSignal, signalCoods[i])
        signalTexts = ["","","",""]

        # display signal timer and vehicle count
        for i in range(0,noOfSignals):  
            signalTexts[i] = font.render(str(signals[i].signalText), True, white, black)
            screen.blit(signalTexts[i],signalTimerCoods[i]) 
            displayText = vehicles[directionNumbers[i]]['crossed']
            vehicleCountTexts[i] = font.render(str(displayText), True, black, white)
            screen.blit(vehicleCountTexts[i],vehicleCountCoods[i])

        # Display current per-lane vehicle counters near stoplines
        render_lane_counts(screen, font)

        timeElapsedText = font.render(("Time Elapsed: "+str(timeElapsed)), True, black, white)
        screen.blit(timeElapsedText,(1100,50))

        # display the vehicles
        for vehicle in simulation:  
            screen.blit(vehicle.currentImage, [vehicle.x, vehicle.y])
            # vehicle.render(screen)
            vehicle.move()
        # Update ambulance priority release
        update_ambulance_priority_state()
        pygame.display.update()

Main()

  
