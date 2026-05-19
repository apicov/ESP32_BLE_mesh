# BLE Mesh Components Usage Guide

This guide explains how to use the reusable BLE Mesh components in your ESP32 projects.

---

## Table of Contents

1. [Overview](#overview)
2. [Provisioner Component](#provisioner-component)
3. [Node Component](#node-component)
4. [Complete Examples](#complete-examples)
5. [Configuration Options](#configuration-options)
6. [Troubleshooting](#troubleshooting)

---

## Overview

This project provides two reusable ESP-IDF components for building BLE Mesh networks:

- **`ble_mesh_provisioner`**: Turn an ESP32 into a provisioner (network controller)
- **`ble_mesh_node`**: Turn an ESP32 into a mesh node (sensor, actuator, etc.)

Both components handle the complexity of BLE Mesh initialization, provisioning, and communication, exposing simple APIs for your application.

---

## Provisioner Component

### What is a Provisioner?

A provisioner is the "network administrator" of a BLE Mesh network. It:
- Scans for unprovisioned devices
- Brings them into the network (assigns addresses and keys)
- Configures them (sets up models and bindings)
- Sends control commands to nodes

### Basic Usage

#### 1. Add Component to Your Project

Copy the `ble_mesh_provisioner` component folder to your project's `components/` directory.

```
your_project/
├── main/
│   └── main.c
├── components/
│   └── ble_mesh_provisioner/
└── CMakeLists.txt
```

#### 2. Include Header

```c
#include "ble_mesh_provisioner.h"
```

#### 3. Configure the Provisioner

```c
// Define provisioner configuration
provisioner_config_t config = {
    .own_address = 0x0001,              // Our address in the mesh
    .node_start_address = 0x0005,       // Start assigning node addresses here
    .match_prefix = {0xdd, 0xdd},       // Only provision devices with this UUID prefix
    .net_idx = 0,                       // Network key index
    .app_idx = 0,                       // Application key index
};
```

#### 4. Set Up Callbacks (Optional)

```c
// Callback when a node is provisioned
void on_node_added(const uint8_t uuid[16], uint16_t unicast, uint8_t elem_num) {
    ESP_LOGI(TAG, "Node provisioned! Address: 0x%04x, Elements: %d", unicast, elem_num);
}

provisioner_callbacks_t callbacks = {
    .node_added = on_node_added,
};
```

#### 5. Initialize and Start

```c
void app_main(void)
{
    // Initialize NVS
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    // Initialize provisioner
    ESP_ERROR_CHECK(provisioner_init(&config, &callbacks));

    // Start provisioning (begin scanning)
    ESP_ERROR_CHECK(provisioner_start());

    ESP_LOGI(TAG, "Provisioner started. Waiting for nodes...");
}
```

### Sending Commands to Nodes

#### Turn LED ON/OFF

```c
// Send Generic OnOff command to a node
uint16_t node_address = 0x0005;  // Address of target node
bool turn_on = true;              // true=ON, false=OFF

esp_err_t err = provisioner_send_onoff(node_address, turn_on);
if (err == ESP_OK) {
    ESP_LOGI(TAG, "Command sent successfully");
}
```

### Getting Network Information

```c
// Get number of provisioned nodes
uint16_t node_count = provisioner_get_node_count();
ESP_LOGI(TAG, "Network has %d nodes", node_count);
```

### Stop Provisioning

```c
// Stop scanning for new nodes (saves power)
provisioner_stop();
```

---

## Node Component

### What is a Node?

A node is a device in the BLE Mesh network. It:
- Broadcasts "unprovisioned device beacons" until provisioned
- Responds to provisioner configuration
- Receives and processes mesh commands
- Can send data back to the provisioner

### Basic Usage (Simple OnOff Node)

#### 1. Add Component to Your Project

Copy the `ble_mesh_node` component folder to your project's `components/` directory.

#### 2. Include Headers

```c
#include "ble_mesh_node.h"
```

#### 3. Define Callbacks

```c
// Called when provisioning is complete
void on_provisioned(uint16_t unicast_addr) {
    ESP_LOGI(TAG, "Provisioned! My address: 0x%04x", unicast_addr);
}

// Called when OnOff state changes
void on_onoff_changed(uint8_t onoff) {
    ESP_LOGI(TAG, "LED state changed: %s", onoff ? "ON" : "OFF");
    gpio_set_level(LED_GPIO, onoff);  // Control actual LED
}

// Called when node is reset
void on_reset(void) {
    ESP_LOGI(TAG, "Node reset - restarting...");
    esp_restart();
}
```

#### 4. Configure the Node

```c
node_config_t config = {
    .device_uuid_prefix = {0xdd, 0xdd},  // Must match provisioner's filter
    .callbacks = {
        .provisioned = on_provisioned,
        .onoff_changed = on_onoff_changed,
        .reset = on_reset,
    }
};
```

#### 5. Initialize and Start

```c
void app_main(void)
{
    // Initialize NVS
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    // Configure LED GPIO
    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << LED_GPIO),
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&io_conf);

    // Initialize node
    ESP_ERROR_CHECK(node_init(&config));

    // Start node (begin broadcasting as unprovisioned)
    ESP_ERROR_CHECK(node_start());

    ESP_LOGI(TAG, "Node started. Waiting for provisioner...");
}
```

### Advanced Usage (Multi-Model Node)

For nodes with multiple models (OnOff, Level, Sensor, etc.), see the M5Stick IMU example in `m5stick_with_imu/`.

The extensible API allows configuring custom models:

```c
// Example: Node with OnOff and Sensor models
mesh_sensor_config_t sensors[] = {
    {.type = SENSOR_TEMPERATURE, .read = read_temp, .publish_period_ms = 10000},
};

mesh_model_config_t models[] = {
    MESH_MODEL_ONOFF(led_callback, 0, NULL),
    MESH_MODEL_SENSOR(sensors, 1),
};

node_config_t config = {
    .device_uuid_prefix = {0xdd, 0xdd},
    .models = models,
    .model_count = 2,
};
```

---

## Complete Examples

### Example 1: Simple LED Controller

**Provisioner** (sends ON/OFF commands):

```c
#include "nvs_flash.h"
#include "ble_mesh_provisioner.h"

#define TAG "LED_CONTROLLER"

void on_node_added(const uint8_t uuid[16], uint16_t unicast, uint8_t elem_num) {
    ESP_LOGI(TAG, "New node: 0x%04x", unicast);
}

void app_main(void)
{
    nvs_flash_init();

    provisioner_config_t config = {
        .own_address = 0x0001,
        .node_start_address = 0x0005,
        .match_prefix = {0xdd, 0xdd},
        .net_idx = 0,
        .app_idx = 0,
    };

    provisioner_callbacks_t callbacks = {
        .node_added = on_node_added,
    };

    provisioner_init(&config, &callbacks);
    provisioner_start();

    // Wait for nodes to be provisioned, then control them
    vTaskDelay(pdMS_TO_TICKS(10000));  // Wait 10s

    // Turn LED on node 0x0005 ON
    provisioner_send_onoff(0x0005, true);

    vTaskDelay(pdMS_TO_TICKS(5000));

    // Turn it OFF
    provisioner_send_onoff(0x0005, false);
}
```

**Node** (LED device):

```c
#include "nvs_flash.h"
#include "driver/gpio.h"
#include "ble_mesh_node.h"

#define TAG "LED_NODE"
#define LED_GPIO 2

void on_onoff_changed(uint8_t onoff) {
    gpio_set_level(LED_GPIO, onoff);
    ESP_LOGI(TAG, "LED: %s", onoff ? "ON" : "OFF");
}

void app_main(void)
{
    nvs_flash_init();

    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << LED_GPIO),
        .mode = GPIO_MODE_OUTPUT,
    };
    gpio_config(&io_conf);

    node_config_t config = {
        .device_uuid_prefix = {0xdd, 0xdd},
        .callbacks = {
            .onoff_changed = on_onoff_changed,
        }
    };

    node_init(&config);
    node_start();
}
```

### Example 2: IMU Sensor Node (M5Stick)

See the complete implementation in `m5stick_with_imu/main/m5stick_mesh_imu.cpp`.

This example demonstrates:
- Custom vendor model for efficient data transfer
- FreeRTOS task integration
- Data compression (int8_t encoding)
- High-frequency sensor publishing (10 Hz)

Key concepts:
```cpp
// Compressed data structure (8 bytes total - no segmentation!)
typedef struct {
    uint16_t timestamp_ms;
    int8_t accel_x, accel_y, accel_z;  // 0.1g units
    int8_t gyro_x, gyro_y, gyro_z;     // 10 dps units
} __attribute__((packed)) imu_compact_data_t;

// Publish function
void publish_imu_data(void) {
    imu_compact_data_t data = {
        .timestamp_ms = get_timestamp(),
        .accel_x = (int8_t)(accel_x / 100),  // mg → 0.1g
        // ... compress other axes
    };

    mesh_model_send_vendor(0, VENDOR_MODEL_OP_IMU_DATA,
                          (uint8_t*)&data, sizeof(data), 0x0001);
}

// Publishing task (priority 3 - lower than mesh tasks!)
void imu_publish_task(void *pvParameters) {
    while(1) {
        M5.Imu.update();
        read_imu_data();
        publish_imu_data();
        vTaskDelay(pdMS_TO_TICKS(100));  // 10 Hz
    }
}

xTaskCreate(imu_publish_task, "imu_publish", 4096, NULL, 3, NULL);
```

---

## Configuration Options

### Provisioner Configuration

```c
typedef struct {
    uint16_t own_address;           // Provisioner's mesh address (usually 0x0001)
    uint16_t node_start_address;    // Start assigning node addresses here (e.g., 0x0005)
    uint8_t  match_prefix[2];       // UUID prefix filter (e.g., {0xdd, 0xdd})
    uint16_t net_idx;               // Network key index (usually 0)
    uint16_t app_idx;               // Application key index (usually 0)
} provisioner_config_t;
```

### Node Configuration

```c
typedef struct {
    uint8_t device_uuid_prefix[2];  // Must match provisioner's filter
    node_callbacks_t callbacks;     // Optional callbacks
} node_config_t;
```

### sdkconfig Settings

Critical buffer settings for high-frequency data (like IMU streaming):

```
CONFIG_BLE_MESH_ADV_BUF_COUNT=60           # Network buffers
CONFIG_BLE_MESH_BLE_ADV_BUF_COUNT=20       # HCI buffers (CRITICAL for IMU!)
CONFIG_BLE_MESH_TX_SEG_MAX=32              # Max segments per message
```

To modify these:
```bash
cd your_project
idf.py menuconfig
# Navigate to: Component config → BLE Mesh → BLE Mesh Config
```

---

## Troubleshooting

### Provisioning Fails

**Symptom**: Nodes don't get provisioned

**Solutions**:
1. Check UUID prefix matches:
   - Provisioner: `match_prefix = {0xdd, 0xdd}`
   - Node: `device_uuid_prefix = {0xdd, 0xdd}`

2. Verify provisioner started:
   ```c
   provisioner_start();  // Don't forget this!
   ```

3. Check logs for "Unprovisioned device found"

### Buffer Exhaustion

**Symptom**: `W BLE_MESH: Buf alloc failed` or `E BLE_MESH: Out of network buffers`

**Solutions**:
1. Increase HCI buffers (most common fix):
   ```
   CONFIG_BLE_MESH_BLE_ADV_BUF_COUNT=20  # Was 3
   ```

2. Reduce publishing frequency:
   ```c
   vTaskDelay(pdMS_TO_TICKS(100));  // 10 Hz → slower
   ```

3. Compress data to fit in single segment (≤11 bytes):
   ```c
   // BAD: 16 bytes = 2 segments
   struct { int16_t accel[3]; int16_t gyro[3]; };

   // GOOD: 8 bytes = 1 segment
   struct { int8_t accel[3]; int8_t gyro[3]; uint16_t timestamp; };
   ```

4. Use lower-priority task for publishing:
   ```c
   xTaskCreate(publish_task, "publish", 4096, NULL, 3, NULL);  // Priority 3
   ```

### Messages Not Received

**Symptom**: Provisioner doesn't receive data from nodes

**Solutions**:
1. Check node is provisioned:
   ```c
   uint16_t count = provisioner_get_node_count();
   ESP_LOGI(TAG, "Nodes: %d", count);  // Should be > 0
   ```

2. Verify AppKey binding (automatic in these components)

3. Check destination address in node publish:
   ```c
   mesh_model_send_vendor(0, opcode, data, len, 0x0001);  // Send to provisioner
   ```

4. Enable vendor model callback in provisioner:
   ```c
   esp_ble_mesh_register_custom_model_callback(mesh_vendor_client_cb);
   ```

### Node Not Responding to Commands

**Symptom**: `provisioner_send_onoff()` doesn't control LED

**Solutions**:
1. Verify node callback is set:
   ```c
   .callbacks = { .onoff_changed = my_callback }
   ```

2. Check target address is correct:
   ```c
   provisioner_send_onoff(0x0005, true);  // Use actual node address
   ```

3. Verify node has Generic OnOff Server model

### Data Corruption

**Symptom**: IMU values are incorrect or garbage

**Solutions**:
1. Use `__attribute__((packed))` on data structures:
   ```c
   typedef struct {
       uint16_t timestamp;
       int8_t data[6];
   } __attribute__((packed)) my_data_t;
   ```

2. Match encoding/decoding:
   ```c
   // Encode (node)
   int8_t encoded = (int8_t)(value_mg / 100);  // mg → 0.1g

   // Decode (provisioner)
   float decoded = encoded * 0.1f;  // 0.1g → g
   ```

3. Check endianness for multi-byte values (ESP32 is little-endian)

---

## Key Learning Points

### 1. BLE Mesh Segmentation
- Messages >11 bytes are split into multiple segments
- Each segment uses a buffer
- Segmentation increases latency and buffer usage
- **Solution**: Keep messages ≤11 bytes when possible

### 2. Buffer Management
- Two buffer pools: Network buffers (60) and HCI buffers (3→20)
- HCI buffers are the bottleneck for high-frequency data
- Buffers are freed ~30-50ms after transmission
- **Solution**: Increase `CONFIG_BLE_MESH_BLE_ADV_BUF_COUNT`

### 3. FreeRTOS Task Priorities
- BLE Mesh advertising tasks run at priority ~5-8
- Application tasks must be lower priority (e.g., 3)
- Higher priority = preempts lower tasks
- **Solution**: Use priority ≤3 for data publishing tasks

### 4. Data Compression
- Trade precision for efficiency
- Example: int16_t (±32K range) → int8_t (±127 range)
- Scale appropriately (e.g., mg÷100 = 0.1g units)
- **Solution**: Compress to fit 8-11 bytes total

### 5. Network Scalability
- Single 8-byte message at 10 Hz = 80 bytes/s
- 50 nodes × 80 bytes/s = 4000 bytes/s
- BLE Mesh can handle this with proper buffer config
- **Solution**: Minimize message size for scalability

---

## Further Reading

- **ESP-IDF BLE Mesh Documentation**: https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/esp-ble-mesh/ble-mesh-index.html
- **Bluetooth SIG Mesh Specification**: https://www.bluetooth.com/specifications/specs/mesh-protocol/
- **This codebase**: See `BLE_CODE_STUDY_GUIDE.md` for detailed code walkthrough

---

## License

These components are provided as examples for ESP-IDF development.
