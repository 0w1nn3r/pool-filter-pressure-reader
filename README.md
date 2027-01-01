# Pool Filter Pressure Reader

A pressure monitoring system for pool filters using a NodeMCU ESP8266 and an analog pressure sensor.

## Features

- Real-time pressure monitoring with analog pressure sensor
- OLED display showing current pressure and WiFi status (optional - system works without display)
- Web interface for remote monitoring with visual pressure gauge
- Automatic backflush control with configurable threshold and duration
- Optional post-flush circulation pump shutdown using a second relay output
- Scheduled backflush operations with support for multiple schedules
- Backflush event logging with timestamps and pressure readings
- NTP time synchronization and geo based time zone detection for accurate timestamps
- Pressure history logging with graphical display
- Automatic space management to prevent running out of storage
- WiFi settings management directly from the web interface
- Persistent settings storage using the flash filesystem
- JSON API endpoint for integration with other systems
- [Home Assistant integration](#home-assistant) for monitoring and control
- WiFi configuration portal for easy setup
- Web based firmware upgrade facility
- Reset button to clear all settings when needed

## Hardware Requirements

- NodeMCU Lolin V3 Module ESP8266 ESP-12E
- 3-wire analog pressure sensor
- 128x64 OLED display with SSD1315 chip (I2C interface)
- Push button for resetting settings
- Relay module for backflush control
- Optional second relay module for circulation pump control
- Internet connection for NTP time synchronization
- Jumper wires
- Power supply (USB or external)

## Wiring

### Pressure Sensor
- Red wire: 3.3V
- Black wire: GND
- Yellow/Signal wire: A0 (Analog input)

### OLED Display (I2C)
- VCC: 3.3V
- GND: GND
- SCL: D1 (GPIO 5)
- SDA: D2 (GPIO 4)

### Reset Button
- Control pin: D7 (GPIO13)
- Connect to ground (with pull-up resistor enabled internally)

### Backflush Relay
- Control pin: D5 (GPIO14)
- VCC: External power source appropriate for your relay
- GND: Common ground

### Circulation Pump Relay (Optional)
- Control pin: D8 (GPIO15)
- VCC: External power source appropriate for your relay
- GND: Common ground

## Software Setup

1. Install PlatformIO IDE (VSCode extension or standalone)
2. Clone or download this repository
3. Open the project in PlatformIO
4. Build and upload the project to your NodeMCU
5. if needed calibrate the pressue sensor by setting measuring the pressue using a separate gauge and entering the sensor voltage and pressure into the web interface at various different pressures.

## Usage

1. Power on the device
2. On first boot, the device will create an open WiFi access point named "PoolPressure-Setup"
3. Connect to this network (no password required)
4. A configuration portal will automatically open (or navigate to 192.168.4.1)
5. Enter your WiFi credentials in the portal
6. After connecting, the OLED display will show the current pressure and WiFi status
7. The device will automatically synchronize time with an NTP server
8. Access the web interface by navigating to the IP address shown on the OLED display
9. Configure the backflush settings (threshold pressure, duration and optional post flush pump off time) on the web interface
10. The device will automatically activate the backflush relay when pressure exceeds the threshold
11. If configured, the circulation pump relay will turn off the pump for the selected number of minutes after a backflush finishes
12. Each backflush event is logged with timestamp and pressure reading
13. View the backflush event log by clicking the "Backflush Log" link on the main page
14. The web page auto-updates live
15. For programmatic access, use the `/api` endpoint which returns JSON data

### Display Layout

The OLED display layout looks like this:

```
+----------------------------+
| WiFi:[||| ]  IP:2.42       |
|                            |
|                            |
|         1.4     bar        |
|                            |
|                            |
| Threshold: 2.0 bar         |
+----------------------------+
```

The top row shows WiFi signal strength and the last two octets of the IP address. The center shows the current pressure reading in bar with large digits for easy reading. The bottom row shows either the backflush threshold, active backflush status with countdown or the next scheduled backflush.

### Resetting All Settings

1. Press and hold the reset button while powering on the device
2. The display will show a countdown 
3. Release the button after countdown ends and the device will clear all settings (WiFi credentials, backflush configuration, stored history, schedules etc.)
4. The device will restart and enter configuration mode
5. Holding for 3 seconds while the device is powered just reboots it

## Troubleshooting

- If the display shows incorrect pressure readings, check the sensor calibration values
- If WiFi configuration fails, press the reset button while powering on to clear settings
- For analog reading issues, ensure the pressure sensor is properly connected to A0
- If the backflush relay doesn't activate, check the wiring and relay power supply
- If the device is stuck in a reboot loop, try flashing the firmware again
- If no OLED display is connected, the system will continue to function normally - use the web interface for monitoring
- To verify the system is working without a display, check the serial monitor for status messages

## Web Interface

### Main Interface (`/`)
- Real-time pressure gauge display
- Current backflush configuration
- System status and sensor readings
- Navigation to all other sections

### Backflush Management
- `/backflush` - Configure backflush settings (threshold, duration and post flush pump off time)
- `/manualbackflush` (POST) - Trigger a manual backflush operation
- `/stopbackflush` (POST) - Stop an active backflush
- `/log` - View backflush event history
- `/clearlog` - Clear the backflush event log

### Pressure Monitoring
- `/pressure` - Interactive pressure history graph with zooming
- `/pressure.csv` - Download pressure history in CSV format
- `/clearpressure` - Clear pressure history data

### System Configuration
- `/settings` - Device settings and status
- `/sensorconfig` (POST) - Update pressure sensor configuration
- `/setretention` (POST) - Configure data retention settings
- `/wifi` - WiFi network configuration
  - Scan for available networks
  - Connect to new networks
  - Reset WiFi configuration

### Scheduling
- `/schedule` - Manage automated backflush schedules
- `/scheduleupdate` (POST) - Add or update a schedule
- `/scheduledelete` (POST) - Remove a schedule

### System Updates
- `/ota` (POST) - Enable OTA update mode
- `/otaupload` - Web-based firmware upload interface

### API Endpoints
- `/api` - JSON API with current status and sensor readings
  - Returns pressure, voltage, backflush status, pump off time, and system info
  - Used by the [Home Assistant integration](#home-assistant)

## Home Assistant

The `custom_components/pool_filter` folder is a Home Assistant integration for this device. It talks to the device directly over your local network, using the web interface already in the firmware, so no reflashing and no MQTT broker are needed. It requires Home Assistant 2026.2 or later.

### Install with the Marketplace (Home Assistant 2026.11 or later)

1. Go to Settings > Marketplace and choose "Add from link"
2. Enter `https://github.com/0w1nn3r/pool-filter-pressure-reader`. Home Assistant may ask you to connect a GitHub account
3. Open the repository's page and install it. If Home Assistant asks for a restart, restart it

On older versions, add the same address to HACS as a custom repository with type "Integration".

### Install manually

1. Copy `custom_components/pool_filter` into the `custom_components` folder inside your Home Assistant configuration folder (create it if it doesn't exist)
2. Restart Home Assistant

### Set up

1. Go to Settings > Devices & services > Add integration and pick "Pool Filter Backflush"
2. Enter the device's IP address, shown on the OLED display and in your router

Give the device a fixed IP address in your router. If the address changes, use "Reconfigure" on the integration.

### Entities

| Entity | Type | What it does |
|---|---|---|
| Backflush | Valve | Open starts a timed backflush, close stops it early. The device closes it by itself when the time is up |
| Pressure | Sensor | Filter pressure in bar |
| Last backflush | Sensor | When it ran, with the trigger (auto, manual or scheduled), starting pressure and planned duration |
| Next scheduled backflush | Sensor | Unknown when no schedule is set |
| Circulation pump paused | Binary sensor | On while the pump is held off after a backflush |
| Backflush enabled | Switch | Master switch. Off blocks automatic, scheduled and manual backflushes |
| Backflush threshold | Number | Pressure that triggers a backflush |
| Backflush duration | Number | 5 to 300 seconds |
| Pump pause after backflush | Number | 0 to 120 minutes |
| Uptime | Sensor | Disabled by default |

Schedules, calibration and WiFi are still managed on the device's own web pages.

### Good to know

- The device is read every 10 seconds, and every 2 seconds during a backflush
- The highest threshold you can set is the lower of the sensor's maximum pressure and the last calibration point. Readings never go above the last calibration point, so a higher threshold would never trigger
- While backflushing is enabled, a threshold at or below the current pressure is refused, because it would start a backflush immediately
- On firmware v.1.2 and earlier, stopping a backflush early skips the pump pause, and a scheduled backflush replaces the configured duration with its own until the device restarts. Changing any setting in the meantime saves that duration permanently. Newer firmware fixes both

## Over-The-Air Updates

The device supports multiple methods for Over-The-Air (OTA) firmware updates:

### Web-Based Update
1. Navigate to the `/ota` page
2. Click "Enable OTA Update"
3. Use the web form to upload the new firmware file
4. The device will automatically reboot after successful update

### Using Arduino IDE
1. Navigate to the `/ota` page and click "Enable OTA Update"
2. In Arduino IDE, select "Tools" > "Port" > "[device_name] at [IP]"
3. Select "Sketch" > "Upload"

### Using PlatformIO
1. Navigate to the `/ota` page and click "Enable OTA Update"
2. Update your `platformio.ini` with the device's IP address:
   ```ini
   upload_protocol = espota
   upload_port = [device_ip]  # or use the device's .local address (e.g., pool-filter.local)
   ```
3. Run `pio run -t upload`

### Update Notes
- OTA updates are enabled for 5 minutes after activation
- The device will automatically disable OTA updates after the timeout period
- Current firmware version and update status are shown on the settings page
- The device will automatically reboot after a successful update

### Alternative Methods (Advanced)

#### Using ESP8266 Flasher Tool (Windows)
1. Download [ESP8266 Flasher](https://github.com/nodemcu/nodemcu-flasher)
2. Run the application
3. Select the downloaded firmware file
4. Set the address to `pool-filter.local` or the device's IP
5. Click Flash

#### Using espota.py
```bash
python3 espota.py -i pool-filter.local -p 8266 -f firmware.bin
```

For security, the OTA update window is limited to 5 minutes. After this time, OTA updates will be disabled until re-enabled through the web interface.

### Troubleshooting

- Make sure your computer and the device are on the same WiFi network
- If `pool-filter.local` doesn't work, use the device's IP address (shown in the Settings page)
- If the update fails, try power cycling the device and starting over
- The LED will blink during the update - don't power off the device during this time

## Future Improvements

- Implement MQTT support for IoT integration
- Email or push notifications for backflush events
- Mobile app integration
- Predictive maintenance alerts based on pressure trends

## Screenshots

<img width="819" alt="Screenshot 2025-05-31 at 10 48 08" src="https://github.com/user-attachments/assets/6109c096-1ad7-4dc5-9fb5-ca21ab407440" />

<img width="1381" alt="Screenshot 2025-05-31 at 18 24 52" src="https://github.com/user-attachments/assets/758b265a-4bcf-4d9f-94f2-9a7130f6151f" />
