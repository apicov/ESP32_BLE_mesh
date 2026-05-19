#!/usr/bin/env python3
"""
MQTT Data Collector for BLE Mesh Sensor Data

Subscribes to IMU and heart rate MQTT topics and saves data to CSV files.
Each CSV file is timestamped with the current date and time.
"""

import os
import json
import csv
from datetime import datetime
from pathlib import Path
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# MQTT Configuration from environment
MQTT_BROKER = os.getenv('MQTT_BROKER', 'localhost')
MQTT_PORT = int(os.getenv('MQTT_PORT', '1883'))
MQTT_USERNAME = os.getenv('MQTT_USERNAME', '')
MQTT_PASSWORD = os.getenv('MQTT_PASSWORD', '')
MQTT_TOPIC_PREFIX = os.getenv('MQTT_TOPIC_PREFIX', 'mesh')
OUTPUT_DIR = os.getenv('OUTPUT_DIR', './data')

# Create output directory if it doesn't exist
Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

# Generate timestamped CSV filenames
timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
imu_csv_filename = os.path.join(OUTPUT_DIR, f'imu_data_{timestamp_str}.csv')
heartrate_csv_filename = os.path.join(OUTPUT_DIR, f'heartrate_data_{timestamp_str}.csv')

# CSV file handles and writers
imu_file = None
imu_writer = None
heartrate_file = None
heartrate_writer = None


def setup_csv_files():
    """Initialize CSV files with headers"""
    global imu_file, imu_writer, heartrate_file, heartrate_writer

    # IMU CSV: timestamp, node, time_ms, accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z
    imu_file = open(imu_csv_filename, 'w', newline='')
    imu_writer = csv.writer(imu_file)
    imu_writer.writerow([
        'timestamp', 'node', 'time_ms',
        'accel_x_g', 'accel_y_g', 'accel_z_g',
        'gyro_x_dps', 'gyro_y_dps', 'gyro_z_dps'
    ])
    print(f"✓ Created IMU CSV: {imu_csv_filename}")

    # Heart rate CSV: timestamp, node, heartrate_bpm, device_timestamp_ms
    heartrate_file = open(heartrate_csv_filename, 'w', newline='')
    heartrate_writer = csv.writer(heartrate_file)
    heartrate_writer.writerow(['timestamp', 'node', 'heartrate_bpm', 'device_timestamp_ms'])
    print(f"✓ Created Heart Rate CSV: {heartrate_csv_filename}")


def on_connect(client, userdata, flags, rc):
    """Callback when connected to MQTT broker"""
    if rc == 0:
        print(f"✓ Connected to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")

        # Subscribe to IMU and heart rate topics
        imu_topic = f"{MQTT_TOPIC_PREFIX}/imu/#"
        heartrate_topic = f"{MQTT_TOPIC_PREFIX}/heartrate/#"

        client.subscribe(imu_topic)
        client.subscribe(heartrate_topic)

        print(f"✓ Subscribed to: {imu_topic}")
        print(f"✓ Subscribed to: {heartrate_topic}")
        print("\nListening for messages... (Press Ctrl+C to stop)\n")
    else:
        print(f"✗ Failed to connect, return code {rc}")


def on_message(client, userdata, msg):
    """Callback when a message is received"""
    try:
        # Parse JSON payload
        payload = json.loads(msg.payload.decode())
        current_timestamp = datetime.now().isoformat()

        # Handle IMU data
        if '/imu/' in msg.topic:
            node = payload.get('node', 'unknown')
            time_ms = payload.get('time', 0)
            accel = payload.get('accel', {})
            gyro = payload.get('gyro', {})

            imu_writer.writerow([
                current_timestamp,
                node,
                time_ms,
                accel.get('x', 0),
                accel.get('y', 0),
                accel.get('z', 0),
                gyro.get('x', 0),
                gyro.get('y', 0),
                gyro.get('z', 0)
            ])
            imu_file.flush()  # Ensure data is written immediately

            print(f"[IMU] {node} | a=({accel.get('x', 0):.1f}, {accel.get('y', 0):.1f}, {accel.get('z', 0):.1f})g | "
                  f"g=({gyro.get('x', 0)}, {gyro.get('y', 0)}, {gyro.get('z', 0)})dps")

        # Handle heart rate data
        elif '/heartrate/' in msg.topic:
            node = payload.get('node', 'unknown')
            heartrate = payload.get('heartrate', 0)
            device_timestamp = payload.get('timestamp', 0)

            heartrate_writer.writerow([
                current_timestamp,
                node,
                heartrate,
                device_timestamp
            ])
            heartrate_file.flush()  # Ensure data is written immediately

            print(f"[HR]  {node} | {heartrate} bpm")

    except json.JSONDecodeError as e:
        print(f"✗ Failed to parse JSON: {e}")
    except Exception as e:
        print(f"✗ Error processing message: {e}")


def on_disconnect(client, userdata, rc):
    """Callback when disconnected from MQTT broker"""
    if rc != 0:
        print(f"⚠ Unexpected disconnection (code {rc})")


def cleanup():
    """Close CSV files"""
    if imu_file:
        imu_file.close()
        print(f"\n✓ Closed IMU CSV: {imu_csv_filename}")
    if heartrate_file:
        heartrate_file.close()
        print(f"✓ Closed Heart Rate CSV: {heartrate_csv_filename}")


def main():
    """Main function"""
    print("=" * 60)
    print("MQTT Data Collector for BLE Mesh Sensor Data")
    print("=" * 60)
    print(f"MQTT Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print(f"Topic Prefix: {MQTT_TOPIC_PREFIX}")
    print(f"Output Directory: {OUTPUT_DIR}")
    print("=" * 60 + "\n")

    # Setup CSV files
    setup_csv_files()

    # Create MQTT client
    client = mqtt.Client()

    # Set username/password if provided
    if MQTT_USERNAME and MQTT_PASSWORD:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
        print(f"✓ Using authentication (username: {MQTT_USERNAME})")

    # Set callbacks
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    # Connect to broker
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)

        # Start listening loop
        client.loop_forever()

    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user")
    except Exception as e:
        print(f"\n✗ Error: {e}")
    finally:
        cleanup()
        client.disconnect()


if __name__ == '__main__':
    main()
