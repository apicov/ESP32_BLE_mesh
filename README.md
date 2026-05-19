# ESP32 BLE Mesh Projects

A collection of ESP32-based projects utilizing Bluetooth Low Energy (BLE) for various IoT applications including sensor monitoring, mesh networking, and device control.

## Projects

- **esp32c3_drum_pad** - Drum pad controller using ESP32-C3
- **esp32c3_gateway** - BLE gateway node
- **esp32c3_heartrate_monitor_bridge** - Heart rate monitor BLE bridge
- **esp32c3_neopixel** - NeoPixel LED control via BLE
- **esp32c3_node** - Basic BLE mesh node
- **esp32_provisioner** - BLE mesh provisioner
- **m5stick_ble_imu** - M5Stick with IMU sensor via BLE
- **m5stick_mqtt_imu** - M5Stick IMU with MQTT connectivity
- **m5stick_with_imu** - M5Stick IMU base implementation
- **smartphone_sensors** - Smartphone sensor integration

## Components

Shared components and libraries used across projects are located in the `components/` directory.

## Data Collection

- **mqtt_data_collector.py** - Python script for collecting and processing MQTT sensor data

## Setup

1. Clone this repository
2. Copy `.env.example` to `.env` and configure your settings
3. Install Python dependencies: `pip install -r requirements.txt`
4. Navigate to the specific project directory you want to build
5. Follow ESP-IDF build process:
   ```bash
   idf.py build
   idf.py flash
   ```

## Requirements

- ESP-IDF framework
- Python 3.x (for data collection scripts)
- ESP32-C3 or M5Stick hardware

## Documentation

Additional documentation can be found in the `docs/` directory.
