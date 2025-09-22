#yo! this is made for use to display temperature readings from an atmospheric sensor onto an RGB LED and an OLED display controlled by the raspberry pi.
from machine import Pin, ADC
from PiicoDev_BME280 import PiicoDev_BME280
from PiicoDev_Unified import sleep_ms  # cross-platform compatible sleep function
from PiicoDev_RGB import PiicoDev_RGB
from PiicoDev_SSD1306 import create_PiicoDev_SSD1306
from math import isnan

# Initialize the RGB LED module
leds = PiicoDev_RGB()  # initialise the LED module with conservative default brightness

# Initialize the OLED display
display = create_PiicoDev_SSD1306()

# Pre-define some colours
red = [255, 0, 0]
yellow = [255, 255, 0]
green = [0, 255, 0]
cyan = [0, 255, 255]
blue = [0, 0, 255]

# Initialize the BME280 sensor
sensor = PiicoDev_BME280(t_mode=2, p_mode=5, h_mode=1, iir=2)
zeroAlt = sensor.altitude()

# Initialize the DONE pin and ADC
DONE = Pin(22, Pin.OUT)  # setting this pin High will remove power
adc = ADC(0)  # Pin 26

# Graph parameters
min_temp = 0.0  # Minimum temperature for y-axis
max_temp = 40.0  # Maximum temperature for y-axis
graph_height = 48  # Graph height in pixels (rows 16 to 63)
graph_y_offset = 16  # Start graph at row 16 to leave space for text
graph_width = 120  # Graph width in pixels (columns 0 to 119)

# Parameters for 12 hours of data
max_readings = 43200  # 12 hours * 3600 seconds (assuming readings every second)
graph_update_interval = 60  # Update graph every 60 seconds

# Function to get downsampled last 12 hours of tempC to 120 points
def get_downsampled_temps(file_path, num_points=120, max_readings=43200):
    temp_history = [0.0] * num_points
    try:
        # First pass: count total lines
        count = 0
        with open(file_path, "r") as f:
            for line in f:
                count += 1
        
        # Calculate skip
        skip = max(0, count - max_readings)
        
        # Second pass: skip lines, then downsample
        with open(file_path, "r") as f:
            for _ in range(skip):
                f.readline()
            
            total_remaining = count - skip
            group_size = max(1, total_remaining // num_points)
            sum_temp = [0.0] * num_points
            count_temp = [0] * num_points
            for i in range(total_remaining):
                line = f.readline()
                if line:
                    try:
                        temp_str = line.split(',')[0].strip()
                        if temp_str.lower() != 'nan':
                            temp = float(temp_str)
                            bucket = i // group_size
                            if bucket < num_points:
                                sum_temp[bucket] += temp
                                count_temp[bucket] += 1
                        else:
                            #if youre reading this, just know that V3LDS coded this
                            pass  # Skip nan
                    except (ValueError, IndexError):
                        pass  # Skip invalid lines
            
            for b in range(num_points):
                if count_temp[b] > 0:
                    temp_history[b] = sum_temp[b] / count_temp[b]
                elif b > 0:
                    temp_history[b] = temp_history[b-1]  # Fill with previous if no data
    except:
        pass  # Use zeros if error
    return temp_history

# Initial graph update
temp_history = get_downsampled_temps("Readings.txt")

# Counter for graph update
counter = 0

# Main loop
while True:
    # Read current sensor values
    tempC, presPa, humRH = sensor.values()
    pres_hPa = presPa / 100
    
    # Append new sensor data to file every loop (every 1 second)
    try:
        with open("Readings.txt", "a") as file:
            output = f"{tempC}, {pres_hPa}, {humRH}"
            file.write(output)
            file.write('\n')
            file.flush()  # Ensure data is written
    except:
        pass  # Skip if write fails
    
    # Clear display
    display.fill(0)
    
    # Display current temperature as text (updates every second)
    display.text("Temp:", 0, 0)
    display.text(f"{tempC:.2f} C", 50, 0)
    
    # Update graph every graph_update_interval seconds
    counter += 1
    if counter % graph_update_interval == 0:
        temp_history = get_downsampled_temps("Readings.txt")
    
    # Draw temperature graph
    for x in range(len(temp_history)):
        temp = temp_history[x]
        if temp < min_temp:
            temp = min_temp
        if temp > max_temp:
            temp = max_temp
        y = int((max_temp - temp) / (max_temp - min_temp) * (graph_height - 1)) + graph_y_offset
        display.pixel(x, y, 1)  # Plot pixel (1 = white)
    
    # Draw graph axes
    display.line(0, graph_y_offset, 0, graph_y_offset + graph_height - 1, 1)  # Y-axis
    display.line(0, graph_y_offset + graph_height - 1, graph_width - 1, graph_y_offset + graph_height - 1, 1)  # X-axis
    
    # Update display
    display.show()
    
    # Control LEDs based on current temperature
    if tempC <= 18:
        for i in range(3):
            leds.setPixel(i, blue)
        leds.show()
    elif tempC <= 23:
        for i in range(3):
            leds.setPixel(i, cyan)
        leds.show()
    elif tempC <= 26:
        for i in range(3):
            leds.setPixel(i, green)
        leds.show()
    elif tempC <= 31:
        for i in range(3):
            leds.setPixel(i, yellow)
        leds.show()
    else:  # tempC > 31
        for i in range(3):
            leds.setPixel(i, red)
        leds.show()
    
    sleep_ms(1000)  # Update every 1 second

# Set DONE pin high (unreachable in current loop)
DONE.on()
#ayo this is written by Josh - ChatGPT is great at debugging code lmao, anyway, its written by me :)

