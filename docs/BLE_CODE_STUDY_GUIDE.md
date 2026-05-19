# BLE Mesh Code Study Guide

A comprehensive guide to understanding BLE Mesh by studying this codebase.

---

## Table of Contents

1. [Introduction](#introduction)
2. [Study Path](#study-path)
3. [Core BLE Concepts](#core-ble-concepts)
4. [BLE Mesh Architecture](#ble-mesh-architecture)
5. [Codebase Structure](#codebase-structure)
6. [Step-by-Step Code Walkthrough](#step-by-step-code-walkthrough)
7. [Advanced Topics](#advanced-topics)
8. [Debugging Techniques](#debugging-techniques)

---

## Introduction

This guide will help you understand BLE Mesh by studying the actual implementation in this codebase. It's designed for developers who want to:

- Learn BLE Mesh from real, working code
- Understand ESP-IDF BLE Mesh APIs
- Build their own BLE Mesh applications
- Debug and optimize mesh networks

**Prerequisites**: Basic C programming, ESP-IDF basics, understanding of embedded systems

**Learning Approach**: Start from high-level concepts, then dive into specific code files

---

## Study Path

### Beginner Track (1-2 weeks)

1. **Day 1-2**: Read [Core BLE Concepts](#core-ble-concepts)
2. **Day 3-4**: Study [BLE Mesh Architecture](#ble-mesh-architecture)
3. **Day 5-7**: Follow [Simple Node Walkthrough](#walkthrough-1-simple-ble-mesh-node)
4. **Day 8-10**: Follow [Provisioner Walkthrough](#walkthrough-2-ble-mesh-provisioner)
5. **Day 11-14**: Build your own simple LED controller project

### Intermediate Track (2-4 weeks)

1. **Week 1**: Complete Beginner Track
2. **Week 2**: Study [Callback System](#deep-dive-callback-system)
3. **Week 3**: Follow [IMU Sensor Node Walkthrough](#walkthrough-3-imu-sensor-node-advanced)
4. **Week 4**: Build your own sensor network project

### Advanced Track (1-2 months)

1. **Weeks 1-2**: Complete Intermediate Track
2. **Week 3**: Study [Buffer Management](#advanced-topic-1-buffer-management)
3. **Week 4**: Study [FreeRTOS Integration](#advanced-topic-2-freertos-integration)
4. **Week 5-6**: Study [Data Compression](#advanced-topic-3-data-compression-strategies)
5. **Week 7-8**: Build a production-ready multi-node system

---

## Core BLE Concepts

### What is BLE (Bluetooth Low Energy)?

BLE is a wireless protocol designed for low-power, short-range communication.

**Key Characteristics**:
- **Low Power**: Devices can run for years on a coin cell battery
- **Short Range**: Typically 10-100 meters
- **Low Data Rate**: ~1 Mbps (vs. WiFi's 150+ Mbps)
- **Connection-oriented**: Devices form 1:1 connections (traditional BLE)

**BLE Stack Layers** (bottom to top):

```
┌─────────────────────────┐
│   Application Layer     │  Your app code
├─────────────────────────┤
│   GATT (Attributes)     │  Data organization
├─────────────────────────┤
│   ATT (Protocol)        │  Attribute operations
├─────────────────────────┤
│   L2CAP (Channels)      │  Logical channels
├─────────────────────────┤
│   HCI (Host-Controller) │  Communication interface
├─────────────────────────┤
│   Link Layer            │  Packet handling
├─────────────────────────┤
│   Physical Layer (RF)   │  Radio (2.4 GHz)
└─────────────────────────┘
```

**Traditional BLE Architecture**:
```
Central (Phone)  ←1:1 connection→  Peripheral (Sensor)
```

**Problem with Traditional BLE**:
- Point-to-point only (no mesh networking)
- Limited range (single hop)
- Central device must connect to each peripheral individually

**Solution**: BLE Mesh

---

## BLE Mesh Architecture

### What is BLE Mesh?

BLE Mesh is a networking layer built **on top of** BLE that enables:
- **Many-to-many** communication (not just 1:1)
- **Multi-hop routing** (messages hop through intermediate nodes)
- **Large-scale networks** (10,000+ devices)

**Key Difference**:
```
Traditional BLE:
Phone ←→ Light Bulb (direct connection)

BLE Mesh:
Phone → Node A → Node B → Light Bulb (multi-hop)
      (no direct connection needed!)
```

### Core Mesh Concepts

#### 1. Nodes

Devices in the mesh network.

**Node Types**:
- **Unprovisioned Node**: Not yet part of the network (broadcasting UUID)
- **Provisioned Node**: Part of the network (has address and keys)
- **Relay Node**: Forwards messages for other nodes
- **Low-Power Node**: Sleeps most of the time, wakes periodically
- **Friend Node**: Stores messages for low-power nodes

**In This Codebase**:
- `m5stick_with_imu/`: Provisioned node (sensor)
- `esp32_provisioner/`: Provisioner (also a node!)

#### 2. Provisioning

The process of bringing a device into the network.

**Provisioning Flow**:
```
1. Device boots → Broadcasts "Unprovisioned Device Beacon" with UUID
2. Provisioner discovers device → Matches UUID prefix
3. Provisioner invites device → Device accepts
4. Secure channel established → Exchange public keys
5. Provisioner sends NetKey + Unicast Address → Device joins network
6. Device is now a "Provisioned Node"
```

**Code Reference**:
- Provisioner: `esp32_provisioner/components/ble_mesh_provisioner/src/ble_mesh_provisioner.c:448` (init)
- Node: `m5stick_with_imu/components/ble_mesh_node/src/ble_mesh_node.c` (init)

#### 3. Elements

Addressable entities within a node.

**Concept**:
- Each node has ≥1 elements
- Each element has a unique unicast address
- Each element contains models

**Example - Ceiling Fan Node**:
```
Node (Ceiling Fan)
├── Element 0 (Address 0x0005): Fan Motor
│   └── Generic Level Server (speed control)
└── Element 1 (Address 0x0006): Light
    └── Generic OnOff Server (on/off)
```

**In This Codebase**:
- Most nodes have 1 element (simple devices)
- See: `ble_mesh_provisioner.c:236` (elements array)

#### 4. Models

Define functionality (like "apps" on a smartphone).

**Model Categories**:

**SIG Models** (Bluetooth SIG standardized):
- Generic OnOff (lights, switches)
- Generic Level (dimmers, sliders)
- Sensor (temperature, motion, etc.)
- Light Lightness, Light CTL, etc.

**Vendor Models** (custom):
- Company-specific functionality
- Custom opcodes and data formats

**Model Roles**:
- **Server**: Provides functionality (e.g., Light receives ON/OFF commands)
- **Client**: Controls servers (e.g., Switch sends ON/OFF commands)

**Code Reference**:
- Provisioner models: `ble_mesh_provisioner.c:197`
- Node models: See node component

#### 5. Addresses

**Unicast** (0x0001 - 0x7FFF):
- Unique to one element
- Example: 0x0001 = Provisioner, 0x0005 = First node

**Group** (0xC000 - 0xFEFF):
- Multiple elements can subscribe
- Example: 0xC000 = "All Lights" group

**Virtual** (128-bit UUID):
- UUID-based addressing
- Rarely used in simple applications

**Code Reference**:
- Provisioner address: `provisioner_config.own_address` = 0x0001
- Node addresses: Assigned starting from `provisioner_config.node_start_address`

#### 6. Keys (Security)

BLE Mesh uses a layered security model.

**Key Hierarchy**:
```
Network Key (NetKey)
  └── Application Key (AppKey)
        └── Device Key (DevKey)
```

**Network Key (NetKey)**:
- Encrypts all mesh messages at network layer
- Shared by all nodes in the network
- Can have multiple NetKeys (subnets)

**Application Key (AppKey)**:
- Encrypts application-layer messages
- Bound to a NetKey
- Different apps can have different AppKeys
- Example: AppKey[0] for lights, AppKey[1] for sensors

**Device Key (DevKey)**:
- Unique per device
- Used only for configuration messages
- Never shared between devices

**Code Reference**:
- Key setup: `ble_mesh_provisioner.c:99` (prov_key struct)

#### 7. Messages

**Message Structure** (simplified):
```
┌──────────────────────┐
│  Application Payload │  Your data (e.g., "Turn ON")
├──────────────────────┤
│  AppKey Encryption   │  Encrypted with AppKey
├──────────────────────┤
│  Transport Layer     │  Segmentation, sequence number
├──────────────────────┤
│  NetKey Encryption   │  Encrypted with NetKey
├──────────────────────┤
│  BLE Advertisement   │  Broadcast on BLE channels
└──────────────────────┘
```

**Message Types**:
- **Access Messages**: Application data (OnOff, Level, etc.)
- **Control Messages**: Network control (heartbeat, friend requests)
- **Provisioning Messages**: Provisioning protocol

**Segmentation**:
- BLE Mesh limits: **11 bytes per segment**
- Messages >11 bytes split into multiple segments
- Each segment uses a buffer
- Reassembled at destination

**Code Reference**:
- Sending message: `ble_mesh_provisioner.c:681` (provisioner_send_onoff)
- Receiving message: Callbacks in `ble_mesh_callbacks.c`

---

## Codebase Structure

```
ESP32_BLE_mesh/
│
├── esp32_provisioner/              ← Provisioner device
│   ├── main/
│   │   ├── main.c                  ← Main application
│   │   ├── main_with_mqtt.c        ← MQTT integration
│   │   └── main_with_bridge.c      ← Phone bridge
│   │
│   └── components/
│       ├── ble_mesh_provisioner/   ← Provisioner component ⭐
│       │   ├── include/
│       │   │   └── ble_mesh_provisioner.h    ← Public API
│       │   └── src/
│       │       ├── ble_mesh_provisioner.c    ← Core implementation
│       │       ├── ble_mesh_callbacks.c      ← Event handlers
│       │       └── ble_mesh_storage.c        ← Node storage
│       │
│       ├── ble_mesh_node/          ← Node component (for dual-role)
│       ├── mqtt_bridge/            ← MQTT bridge
│       └── phone_bridge/           ← Phone communication
│
├── m5stick_with_imu/               ← M5Stick IMU sensor node ⭐
│   ├── main/
│   │   └── m5stick_mesh_imu.cpp    ← Main app (heavily commented)
│   │
│   └── components/
│       └── ble_mesh_node/          ← Node component ⭐
│           ├── include/
│           │   ├── ble_mesh_node.h          ← Public API
│           │   └── ble_mesh_models.h        ← Model library
│           └── src/
│               └── ble_mesh_node.c          ← Core implementation
│
├── BLE_MESH_COMPONENTS_USAGE_GUIDE.md  ← How to use components
└── BLE_CODE_STUDY_GUIDE.md             ← This file
```

**⭐ = Start here for learning**

---

## Step-by-Step Code Walkthrough

### Walkthrough 1: Simple BLE Mesh Node

**Goal**: Understand how a node joins the network and responds to commands

**Files to Study** (in order):

#### Step 1: Node Header - Public API

**File**: `esp32_provisioner/components/ble_mesh_node/include/ble_mesh_node.h`

**What to Learn**:
1. Node configuration structure
2. Callback function signatures
3. Public API functions

**Key Concepts**:
```c
// Lines 89-110: Node callbacks
typedef struct {
    void (*provisioned)(uint16_t unicast_addr);  // Called when joined network
    void (*onoff_changed)(uint8_t onoff);        // Called on LED command
    void (*reset)(void);                         // Called on factory reset
} node_callbacks_t;

// Lines 117-132: Node configuration
typedef struct {
    uint8_t device_uuid_prefix[2];  // UUID prefix (e.g., {0xdd, 0xdd})
    node_callbacks_t callbacks;     // Optional callbacks
} node_config_t;

// Lines 158: Initialize node
esp_err_t node_init(const node_config_t *config);

// Lines 181: Start node (begin broadcasting)
esp_err_t node_start(void);
```

**Study Questions**:
1. Why is `device_uuid_prefix` important?
2. What's the difference between `node_init()` and `node_start()`?
3. When are callbacks invoked?

**Answers**:
1. Provisioners filter devices by UUID prefix (only provision matching devices)
2. `init()` sets up BLE/mesh stack, `start()` begins broadcasting as unprovisioned
3. Callbacks fire on mesh events (provisioning complete, state changes, etc.)

#### Step 2: Node Implementation - Initialization

**File**: `esp32_provisioner/components/ble_mesh_node/src/ble_mesh_node.c`

**Focus on**: Initialization sequence

**Key Functions** (study in order):

1. **`node_init()`** - Entry point
   ```c
   esp_err_t node_init(const node_config_t *config) {
       // 1. Initialize NVS (for storing mesh credentials)
       nvs_flash_init();

       // 2. Initialize Bluetooth controller + host
       bluetooth_init();

       // 3. Generate device UUID
       generate_dev_uuid(dev_uuid, config->device_uuid_prefix);

       // 4. Setup composition data (what models we have)
       // 5. Register callbacks
       // 6. Initialize BLE Mesh stack
       esp_ble_mesh_init(&provision, &composition);
   }
   ```

2. **`bluetooth_init()`** - Start BT stack
   ```c
   static esp_err_t bluetooth_init(void) {
       // Release Classic BT memory (we only need BLE)
       esp_bt_controller_mem_release(ESP_BT_MODE_CLASSIC_BT);

       // Initialize controller (HCI layer)
       esp_bt_controller_init(&bt_cfg);
       esp_bt_controller_enable(ESP_BT_MODE_BLE);

       // Initialize host (Bluedroid stack)
       esp_bluedroid_init();
       esp_bluedroid_enable();
   }
   ```

3. **`generate_dev_uuid()`** - Create unique ID
   ```c
   static void generate_dev_uuid(uint8_t *uuid, const uint8_t *prefix) {
       // UUID structure: [prefix (2 bytes)][MAC (6 bytes)][zeros (8 bytes)]
       uuid[0] = prefix[0];
       uuid[1] = prefix[1];
       memcpy(uuid + 2, esp_bt_dev_get_address(), 6);  // BT MAC
       // Remaining 8 bytes are zeros
   }
   ```

**Study Exercise**:
1. Trace the initialization flow from `node_init()` to BLE stack ready
2. Draw a sequence diagram of the initialization steps
3. Identify where callbacks are registered

#### Step 3: Node Implementation - Provisioning

**Focus on**: How node responds to provisioning

**Key Functions**:

1. **Provisioning Callback** - Handles provisioning events
   ```c
   static void mesh_provisioning_cb(esp_ble_mesh_prov_cb_event_t event,
                                     esp_ble_mesh_prov_cb_param_t *param)
   {
       switch (event) {
       case ESP_BLE_MESH_PROV_REGISTER_COMP_EVT:
           // Mesh stack initialized successfully
           break;

       case ESP_BLE_MESH_NODE_PROV_COMPLETE_EVT:
           // Provisioning complete! We're now part of the network
           uint16_t my_address = param->node_prov_complete.addr;

           // Call user callback
           if (node_callbacks.provisioned) {
               node_callbacks.provisioned(my_address);
           }
           break;
       }
   }
   ```

2. **Configuration Callback** - Handles post-provisioning config
   ```c
   static void mesh_config_server_cb(esp_ble_mesh_cfg_server_cb_event_t event,
                                      esp_ble_mesh_cfg_server_cb_param_t *param)
   {
       switch (event) {
       case ESP_BLE_MESH_CFG_SERVER_STATE_CHANGE_EVT:
           // Configuration changed (AppKey added, model bound, etc.)
           break;
       }
   }
   ```

**Provisioning State Machine**:
```
┌──────────────────┐
│ Unprovisioned    │  Broadcasting UUID beacon
│ (Initial State)  │
└────────┬─────────┘
         │ Provisioner invites
         ▼
┌──────────────────┐
│ Provisioning     │  Exchanging keys, authenticating
└────────┬─────────┘
         │ Success
         ▼
┌──────────────────┐
│ Provisioned      │  Has NetKey and address
│ (Joined Network) │
└────────┬─────────┘
         │ Provisioner configures
         ▼
┌──────────────────┐
│ Configured       │  Has AppKey, models bound
│ (Fully Ready)    │  Can send/receive messages
└──────────────────┘
```

**Study Exercise**:
1. Identify which callback fires when provisioning completes
2. What information does the node receive during provisioning?
3. How does the node store credentials for next boot? (Hint: NVS)

#### Step 4: Node Implementation - Handling Commands

**Focus on**: Receiving and processing Generic OnOff commands

**Key Functions**:

1. **Generic Server Callback** - Handles OnOff commands
   ```c
   static void mesh_generic_server_cb(esp_ble_mesh_generic_server_cb_event_t event,
                                       esp_ble_mesh_generic_server_cb_param_t *param)
   {
       switch (event) {
       case ESP_BLE_MESH_GENERIC_SERVER_STATE_CHANGE_EVT:
           if (param->ctx.recv_op == ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_SET) {
               // OnOff SET command received!
               uint8_t new_state = param->value.state_change.onoff_set.onoff;

               // Update internal state
               onoff_state = new_state;

               // Call user callback (to control actual LED)
               if (node_callbacks.onoff_changed) {
                   node_callbacks.onoff_changed(new_state);
               }
           }
           break;
       }
   }
   ```

**Message Flow** (Provisioner → Node):
```
1. Provisioner calls provisioner_send_onoff(0x0005, true)
   ↓
2. Generic OnOff Client creates SET message
   ↓
3. Message encrypted with AppKey
   ↓
4. Message encrypted with NetKey
   ↓
5. Message broadcast as BLE advertisement
   ↓
6. Node receives advertisement
   ↓
7. Node decrypts NetKey → decrypts AppKey
   ↓
8. Access layer routes to Generic OnOff Server model
   ↓
9. mesh_generic_server_cb() fires
   ↓
10. User callback onoff_changed(true) fires
    ↓
11. User code controls LED: gpio_set_level(LED_GPIO, 1)
```

**Study Exercise**:
1. Trace a command from provisioner to LED turning on
2. Identify all encryption/decryption steps
3. How does the mesh stack know which model to route the message to?

---

### Walkthrough 2: BLE Mesh Provisioner

**Goal**: Understand how a provisioner discovers, provisions, and controls nodes

**Files to Study**:

#### Step 1: Provisioner Header - Public API

**File**: `esp32_provisioner/components/ble_mesh_provisioner/include/ble_mesh_provisioner.h`

**Read**: Lines 1-291 (entire file, heavily commented!)

**Key Concepts**:
```c
// Lines 76-139: Provisioner configuration
typedef struct {
    uint16_t own_address;          // Provisioner's address (0x0001)
    uint16_t node_start_address;   // Where to start assigning (0x0005)
    uint8_t  match_prefix[2];      // UUID filter ({0xdd, 0xdd})
    uint16_t net_idx;              // Network key index
    uint16_t app_idx;              // Application key index
} provisioner_config_t;

// Lines 156: Callback when node provisioned
typedef void (*provisioner_node_added_cb_t)(const uint8_t uuid[16],
                                             uint16_t unicast,
                                             uint8_t elem_num);

// Lines 192: Initialize provisioner
esp_err_t provisioner_init(const provisioner_config_t *config,
                           const provisioner_callbacks_t *callbacks);

// Lines 223: Start provisioning (begin scanning)
esp_err_t provisioner_start(void);

// Lines 273: Send OnOff command to node
esp_err_t provisioner_send_onoff(uint16_t unicast, bool onoff);
```

**Study Questions**:
1. Why does provisioner need its own unicast address?
2. What's the purpose of `node_start_address`?
3. How does UUID matching work?

#### Step 2: Provisioner Implementation - Models

**File**: `esp32_provisioner/components/ble_mesh_provisioner/src/ble_mesh_provisioner.c`

**Focus on**: Understanding provisioner models (lines 73-259)

**Key Structures**:

1. **Client Models** (lines 73-74)
   ```c
   esp_ble_mesh_client_t config_client;  // For configuring nodes
   esp_ble_mesh_client_t onoff_client;   // For controlling OnOff servers
   esp_ble_mesh_client_t sensor_client;  // For receiving sensor data
   ```

2. **Configuration Server** (lines 125-141)
   ```c
   static esp_ble_mesh_cfg_srv_t config_server = {
       .net_transmit = ESP_BLE_MESH_TRANSMIT(2, 20),  // Retransmit settings
       .relay = ESP_BLE_MESH_RELAY_DISABLED,          // Don't relay
       .beacon = ESP_BLE_MESH_BEACON_ENABLED,         // Send beacons
       .default_ttl = 7,                              // Max 7 hops
   };
   ```

3. **Vendor Model** (lines 160-215)
   ```c
   #define VENDOR_MODEL_ID_CLIENT  0x0000
   #define VENDOR_COMPANY_ID       0x0001

   static esp_ble_mesh_model_op_t vendor_model_op[] = {
       ESP_BLE_MESH_MODEL_OP(ESP_BLE_MESH_MODEL_OP_3(0xC0, 0x0001), 0),
       ESP_BLE_MESH_MODEL_OP_END,
   };
   ```

4. **Models Array** (lines 197-202)
   ```c
   static esp_ble_mesh_model_t root_models[] = {
       ESP_BLE_MESH_MODEL_CFG_SRV(&config_server),
       ESP_BLE_MESH_MODEL_CFG_CLI(&config_client),
       ESP_BLE_MESH_MODEL_GEN_ONOFF_CLI(NULL, &onoff_client),
       ESP_BLE_MESH_MODEL_SENSOR_CLI(NULL, &sensor_client),
   };
   ```

5. **Vendor Models Array** (lines 213-215)
   ```c
   static esp_ble_mesh_model_t vendor_models[] = {
       ESP_BLE_MESH_VENDOR_MODEL(VENDOR_COMPANY_ID,
                                  VENDOR_MODEL_ID_CLIENT,
                                  vendor_model_op, NULL, NULL),
   };
   ```

6. **Elements** (lines 236-238)
   ```c
   static esp_ble_mesh_elem_t elements[] = {
       ESP_BLE_MESH_ELEMENT(0, root_models, vendor_models),
   };
   ```

7. **Composition Data** (lines 255-259)
   ```c
   static esp_ble_mesh_comp_t composition = {
       .cid = CID_ESP,
       .element_count = ARRAY_SIZE(elements),
       .elements = elements,
   };
   ```

**Concept - Provisioner as a Node**:
```
The provisioner is ALSO a mesh node!
It has:
  - Elements (1)
  - Models (Config, OnOff Client, Sensor Client, Vendor)
  - Address (0x0001)
  - Keys (NetKey, AppKey)

The difference:
  - It can provision OTHER nodes
  - It has CLIENT models (sends commands)
  - Nodes have SERVER models (receive commands)
```

**Study Exercise**:
1. Draw the provisioner's element/model hierarchy
2. Identify which models are clients vs. servers
3. Why does the provisioner need a Configuration Server?

#### Step 3: Provisioner Implementation - Initialization

**Focus on**: `provisioner_init()` function (lines 448-550)

**Step-by-Step Breakdown**:

```c
esp_err_t provisioner_init(const provisioner_config_t *config,
                           const provisioner_callbacks_t *callbacks)
{
    // STEP 1: Store configuration
    memcpy(&prov_config, config, sizeof(provisioner_config_t));
    if (callbacks) {
        memcpy(&prov_callbacks, callbacks, sizeof(provisioner_callbacks_t));
    }

    // STEP 2: Initialize node storage (tracks provisioned nodes)
    mesh_storage_init();

    // STEP 3: Initialize Bluetooth stack
    bluetooth_init();  // Same as node initialization

    // STEP 4: Generate unique UUID
    generate_dev_uuid(dev_uuid, config->match_prefix);

    // STEP 5: Setup provisioning structure
    esp_ble_mesh_prov_t temp_prov = {
        .uuid = dev_uuid,
        .prov_uuid = dev_uuid,
        .prov_unicast_addr = config->own_address,        // Our address
        .prov_start_address = config->node_start_address, // Assign from here
        // ... other fields
    };
    memcpy(&provision, &temp_prov, sizeof(provision));

    // STEP 6: Setup keys
    prov_key.net_idx = config->net_idx;
    prov_key.app_idx = config->app_idx;
    memset(prov_key.app_key, APP_KEY_OCTET, sizeof(prov_key.app_key));

    // STEP 7: Register callbacks
    esp_ble_mesh_register_prov_callback(mesh_provisioning_cb);
    esp_ble_mesh_register_config_client_callback(mesh_config_client_cb);
    esp_ble_mesh_register_generic_client_callback(mesh_generic_client_cb);
    esp_ble_mesh_register_sensor_client_callback(mesh_sensor_client_cb);
    esp_ble_mesh_register_custom_model_callback(mesh_vendor_client_cb);

    // STEP 8: Initialize BLE Mesh
    esp_ble_mesh_init(&provision, &composition);

    // STEP 9: Set UUID matching filter
    esp_ble_mesh_provisioner_set_dev_uuid_match(config->match_prefix, 2, 0, false);

    return ESP_OK;
}
```

**Study Exercise**:
1. Compare provisioner init vs. node init - what's different?
2. Why do we need `mesh_storage_init()`?
3. What happens in `esp_ble_mesh_register_prov_callback()`?

#### Step 4: Provisioner Implementation - Provisioning Flow

**File**: `esp32_provisioner/components/ble_mesh_provisioner/src/ble_mesh_callbacks.c`

**Focus on**: Automatic provisioning (lines vary, search for these events)

**Key Callback Events**:

1. **Device Found**
   ```c
   case ESP_BLE_MESH_PROVISIONER_PROV_LINK_OPEN_EVT:
       // Provisioning link established
       ESP_LOGI(TAG, "Provisioning link opened");
       break;
   ```

2. **Provisioning Complete**
   ```c
   case ESP_BLE_MESH_PROVISIONER_PROV_COMPLETE_EVT:
       uint16_t node_addr = param->provisioner_prov_complete.unicast_addr;
       uint8_t elem_num = param->provisioner_prov_complete.element_num;

       // Store node info
       mesh_storage_add_node(uuid, node_addr, elem_num);

       // Call user callback
       if (prov_callbacks.node_added) {
           prov_callbacks.node_added(uuid, node_addr, elem_num);
       }

       // Auto-configure the node
       configure_node(node_addr);
       break;
   ```

3. **Auto-Configuration** (custom function)
   ```c
   static void configure_node(uint16_t node_addr)
   {
       // Step 1: Get composition data
       esp_ble_mesh_cfg_client_get_state_t get_state = {0};
       get_state.comp_data_get.page = 0;
       esp_ble_mesh_config_client_get_state(&common, &get_state);

       // Step 2: Add AppKey (in callback after comp data received)
       esp_ble_mesh_cfg_client_set_state_t set_state = {0};
       set_state.app_key_add.net_idx = net_idx;
       set_state.app_key_add.app_idx = app_idx;
       memcpy(set_state.app_key_add.app_key, app_key, 16);
       esp_ble_mesh_config_client_set_state(&common, &set_state);

       // Step 3: Bind models to AppKey (in callback after appkey added)
       // ... bind each model ID to app_idx
   }
   ```

**Automatic Provisioning Flow**:
```
1. provisioner_start() called
   ↓
2. Provisioner starts scanning
   ↓
3. Unprovisioned device beacon received (UUID matches filter)
   ↓
4. ESP_BLE_MESH_PROVISIONER_PROV_LINK_OPEN_EVT
   ↓
5. Secure channel established, keys exchanged
   ↓
6. NetKey and address sent to device
   ↓
7. ESP_BLE_MESH_PROVISIONER_PROV_COMPLETE_EVT
   ↓
8. Auto-configure: Get composition data
   ↓
9. ESP_BLE_MESH_CFG_COMP_DATA_STATUS_EVT
   ↓
10. Auto-configure: Add AppKey to node
    ↓
11. ESP_BLE_MESH_CFG_APP_KEY_STATUS_EVT
    ↓
12. Auto-configure: Bind models to AppKey
    ↓
13. Node fully configured and ready!
```

**Study Exercise**:
1. Trace the provisioning flow from device discovery to fully configured
2. Identify which callbacks handle each step
3. How does the provisioner know which models to bind?

#### Step 5: Provisioner Implementation - Sending Commands

**Focus on**: `provisioner_send_onoff()` (lines 681-718)

**Code Breakdown**:

```c
esp_err_t provisioner_send_onoff(uint16_t unicast, bool onoff)
{
    esp_ble_mesh_generic_client_set_state_t set_state = {0};
    esp_ble_mesh_client_common_param_t common = {0};
    mesh_node_info_t node_info;

    // Verify node exists
    mesh_storage_get_node(unicast, &node_info);

    // Setup addressing and keys
    common.opcode = ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_SET;
    common.model = onoff_client.model;
    common.ctx.net_idx = prov_key.net_idx;   // Which NetKey to use
    common.ctx.app_idx = prov_key.app_idx;   // Which AppKey to use
    common.ctx.addr = unicast;               // Destination address
    common.ctx.send_ttl = 3;                 // Max 3 hops
    common.msg_timeout = 0;                  // Wait forever

    // Setup state to set
    set_state.onoff_set.op_en = false;       // No optional params
    set_state.onoff_set.onoff = onoff ? 1 : 0;
    set_state.onoff_set.tid = 0;             // Transaction ID

    // Send the message!
    esp_ble_mesh_generic_client_set_state(&common, &set_state);

    return ESP_OK;
}
```

**Message Layers**:
```
Application:  onoff=1 (turn on)
     ↓
Access:       Opcode=GEN_ONOFF_SET, Payload={onoff:1, tid:0}
     ↓
Transport:    Add sequence number, segment if needed
     ↓
Network:      Encrypt with NetKey, add network headers
     ↓
Bearer:       Broadcast as BLE advertisement
```

**Study Exercise**:
1. What happens if you send to an address that doesn't exist?
2. Why is `tid` (transaction ID) important?
3. How would you add a transition time (gradual on/off)?

---

### Walkthrough 3: IMU Sensor Node (Advanced)

**Goal**: Understand high-frequency data streaming over BLE Mesh

**File**: `m5stick_with_imu/main/m5stick_mesh_imu.cpp`

This file is **heavily commented** with educational notes. Read it top to bottom!

**Key Learning Points**:

#### 1. The Buffer Exhaustion Problem

**Read**: Lines 19-122 (KEY LEARNING POINTS section)

**Problem**:
```c
// Original approach: 2 messages
struct { int16_t accel[3]; };  // 6 bytes
struct { int16_t gyro[3]; };   // 6 bytes

// Send both at 10 Hz
publish_accel();  // Uses buffers
publish_gyro();   // Uses more buffers
// Result: Buffer exhaustion! ❌
```

**Solution**:
```c
// Compressed approach: 1 message
typedef struct {
    uint16_t timestamp_ms;        // 2 bytes
    int8_t accel_x, accel_y, accel_z;  // 3 bytes (0.1g units)
    int8_t gyro_x, gyro_y, gyro_z;     // 3 bytes (10 dps units)
} __attribute__((packed)) imu_compact_data_t;  // Total: 8 bytes ✓

// Send once at 10 Hz
publish_imu_compact();  // Single message, no segmentation
// Result: Works perfectly! ✓
```

**Why It Works**:
- BLE Mesh segment limit: 11 bytes
- 8 bytes < 11 bytes → **No segmentation needed!**
- Single message = single buffer allocation
- Buffer freed after ~30-50ms
- At 10 Hz (100ms period), buffer is always available

**Study Exercise**:
1. Calculate buffer usage for 2-message vs 1-message approach
2. What's the maximum publish rate with single 8-byte message?
3. How many nodes can coexist at 10 Hz? (Hint: see line 108)

#### 2. Data Compression Strategy

**Read**: Lines 124-195 (Data structure definition and comments)

**Compression Algorithm**:

```c
// BEFORE (int16_t): Range ±32,767
int16_t accel_x_mg = 1500;  // 1.5g in milligrams
int16_t gyro_x_dps = 250;   // 250 degrees/second

// AFTER (int8_t): Range ±127
int8_t accel_x = (int8_t)(1500 / 100);  // = 15 (in 0.1g units)
int8_t gyro_x = (int8_t)(250 / 10);     // = 25 (in 10 dps units)

// Decode (on provisioner):
float accel_g = 15 * 0.1f;      // = 1.5g
int gyro_dps = 25 * 10;         // = 250 dps
```

**Trade-off Analysis**:
```
Precision loss:
  Accel: 1 mg → 100 mg (0.1g)
  Gyro:  1 dps → 10 dps

Acceptable for:
  ✓ Motion detection
  ✓ Gesture recognition
  ✓ Orientation tracking
  ✓ Activity monitoring

NOT acceptable for:
  ✗ High-precision IMU fusion
  ✗ Dead reckoning navigation
```

**Study Exercise**:
1. What's the maximum representable value for accel? Gyro?
2. Design a compression scheme for temperature (-40°C to +125°C, 0.1°C resolution)
3. How would you compress GPS coordinates? (Hint: differential encoding)

#### 3. FreeRTOS Task Priority

**Read**: Lines 289-337 (Task priority explanation)

**Why Priority Matters**:

```c
// BLE Mesh advertising task: Priority ~5-8 (higher)
// IMU publishing task: Priority 3 (lower)

xTaskCreate(imu_publish_task, "imu_publish", 4096, NULL, 3, NULL);
                                                               ↑
                                                        Priority 3
```

**What Happens**:
```
Scenario 1: IMU task at priority 10 (higher than mesh)
  1. IMU task publishes data
  2. Mesh task needs CPU to transmit
  3. IMU task preempts mesh task (higher priority!)
  4. Mesh can't send → buffers accumulate
  5. Buffer exhaustion! ❌

Scenario 2: IMU task at priority 3 (lower than mesh)
  1. IMU task publishes data
  2. Mesh task needs CPU to transmit
  3. Mesh task preempts IMU task (higher priority!)
  4. Mesh sends immediately → buffers freed
  5. Works perfectly! ✓
```

**Study Exercise**:
1. What happens if both tasks have the same priority?
2. Why not just make IMU task priority 0?
3. How does FreeRTOS scheduler decide which task runs?

#### 4. Vendor Model Usage

**Read**: Lines 197-230 (Vendor model definition)

**Why Vendor Model?**

```
Standard Sensor Model:
  - Requires sensor descriptor (metadata)
  - Complex marshalling/unmarshalling
  - Overhead for simple data

Vendor Model:
  - Custom opcode (0xC00001)
  - Raw binary data
  - No overhead
  - Perfect for bulk IMU data!
```

**Implementation**:

```c
// Node side (send):
#define VENDOR_MODEL_OP_IMU_DATA  ESP_BLE_MESH_MODEL_OP_3(0xC0, 0x0001)

imu_compact_data_t data = { /* ... */ };
mesh_model_send_vendor(0,                      // Model index
                      VENDOR_MODEL_OP_IMU_DATA,  // Opcode
                      (uint8_t*)&data,           // Raw data
                      sizeof(data),              // 8 bytes
                      0x0001);                   // Dest address

// Provisioner side (receive):
case ESP_BLE_MESH_MODEL_OPERATION_EVT:
    if (opcode == VENDOR_MODEL_OP_IMU_DATA && length == 8) {
        imu_compact_data_t *imu = (imu_compact_data_t*)data;
        float ax = imu->accel_x * 0.1f;
        // Process data...
    }
```

**Study Exercise**:
1. Design a vendor model for GPS data (lat, lon, altitude, speed)
2. How would you version your vendor model protocol?
3. What's the maximum payload size for a vendor model message?

---

## Advanced Topics

### Advanced Topic 1: Buffer Management

**Deep Dive**: Understanding BLE Mesh buffer pools

#### Buffer Types

**Network Buffers** (`CONFIG_BLE_MESH_ADV_BUF_COUNT`):
- Used by mesh network layer
- Default: 60 buffers
- Size: ~100-200 bytes each
- Purpose: Queueing outgoing and incoming mesh messages

**HCI Buffers** (`CONFIG_BLE_MESH_BLE_ADV_BUF_COUNT`):
- Used by HCI (Host Controller Interface) layer
- **Default: 3 buffers** ← BOTTLENECK!
- Size: ~80 bytes each
- Purpose: Queueing BLE advertisements

#### Buffer Lifecycle

```
1. Application calls publish function
   ↓
2. Access layer creates mesh message
   ↓
3. Transport layer segments (if >11 bytes)
   ↓
4. Network layer encrypts and allocates NETWORK BUFFER
   ↓
5. Bearer layer converts to BLE advertisement
   ↓
6. Allocates HCI BUFFER ← CRITICAL POINT
   ↓
7. BLE controller transmits advertisement (~30-50ms)
   ↓
8. HCI buffer freed ← Buffer available again
   ↓
9. Network buffer freed
```

**Buffer Exhaustion Scenario**:
```
Time 0ms:   Publish message 1 → Alloc HCI buffer 1
Time 10ms:  Publish message 2 → Alloc HCI buffer 2
Time 20ms:  Publish message 3 → Alloc HCI buffer 3
Time 30ms:  Publish message 4 → ❌ NO BUFFERS! (all 3 in use)
Time 50ms:  Message 1 transmitted → Free HCI buffer 1
Time 60ms:  Message 4 finally sent (50ms delay!)
```

**Solution**:
```c
// In sdkconfig or menuconfig:
CONFIG_BLE_MESH_BLE_ADV_BUF_COUNT=20  // Increase from 3 to 20
```

**Calculating Required Buffers**:
```
Publish rate: 10 Hz (100ms period)
Transmission time: ~50ms
Buffers needed: ceil(50ms / 100ms) + safety_margin
              = ceil(0.5) + 2
              = 1 + 2 = 3 minimum

For 50 nodes at 10 Hz:
  Worst case: All nodes publish simultaneously
  Buffers needed: 50 + safety_margin = 60 buffers

Recommended: 2-3x worst case = 120-180 buffers
```

**Study Exercise**:
1. Monitor buffer usage with `esp_ble_mesh_get_net_buf_count()`
2. Calculate required buffers for your application
3. Experiment: What happens at 20 Hz with 3 HCI buffers?

### Advanced Topic 2: FreeRTOS Integration

**Deep Dive**: Task management and synchronization

#### Task Priorities in ESP32

**ESP32 Task Priority Levels**:
```
31  ┐
... │ Reserved for system
26  ┘
25  → Critical (Bluetooth, WiFi drivers)
...
10  → High (BLE Mesh advertising)
 5  → Normal (BLE Mesh processing)
 3  → Low (Application tasks) ← IMU publishing here
 1  → Idle
 0  → Idle task (CPU idle)
```

**BLE Mesh Internal Tasks** (approximate):
```
Task                     Priority   Purpose
─────────────────────────────────────────────────
btController             23         BLE controller
BT_TASK                  19         Bluedroid host
BLE_MESH_ADV_TASK        8          Advertisement transmission
BLE_MESH_NET_TASK        5          Network processing
```

**Rule**: Application publishing tasks must be **lower priority** than mesh tasks!

#### Task Creation Patterns

**Bad** ❌:
```c
xTaskCreate(imu_task, "imu", 4096, NULL, 10, NULL);
                                            ↑
                                    Higher than mesh!
// Result: Mesh starvation, buffer exhaustion
```

**Good** ✓:
```c
xTaskCreate(imu_task, "imu", 4096, NULL, 3, NULL);
                                            ↑
                                    Lower than mesh
// Result: Mesh gets CPU when needed
```

#### Synchronization Primitives

**Semaphore** (for mutual exclusion):
```c
SemaphoreHandle_t mesh_mutex;

void app_main() {
    mesh_mutex = xSemaphoreCreateMutex();
}

void publish_task(void *param) {
    while(1) {
        if (xSemaphoreTake(mesh_mutex, pdMS_TO_TICKS(100))) {
            // Protected section
            publish_data();
            xSemaphoreGive(mesh_mutex);
        }
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}
```

**Queue** (for inter-task communication):
```c
QueueHandle_t imu_queue;

void app_main() {
    imu_queue = xQueueCreate(10, sizeof(imu_data_t));
    xTaskCreate(imu_read_task, "read", 4096, NULL, 5, NULL);
    xTaskCreate(imu_publish_task, "publish", 4096, NULL, 3, NULL);
}

void imu_read_task(void *param) {
    while(1) {
        imu_data_t data;
        read_imu(&data);
        xQueueSend(imu_queue, &data, 0);
        vTaskDelay(pdMS_TO_TICKS(10));  // 100 Hz sampling
    }
}

void imu_publish_task(void *param) {
    imu_data_t data;
    while(1) {
        if (xQueueReceive(imu_queue, &data, portMAX_DELAY)) {
            compress_and_publish(&data);
        }
    }
}
```

**Study Exercise**:
1. Implement a producer-consumer pattern for sensor data
2. Add a queue overflow detection mechanism
3. Measure task CPU usage with `vTaskGetRunTimeStats()`

### Advanced Topic 3: Data Compression Strategies

**Deep Dive**: Maximizing information in minimal bytes

#### Strategy 1: Range Reduction

**Concept**: Reduce precision to fit smaller data type

```c
// Original: int16_t (-32768 to +32767)
int16_t temperature_raw;  // Range: -40°C to +125°C, 0.01°C resolution

// Compressed: int8_t (-128 to +127)
int8_t temperature_compressed;  // Range: -40°C to +125°C, 1°C resolution

// Encode
temperature_compressed = (int8_t)((temperature_raw / 100) - 40);

// Decode
temperature_raw = (temperature_compressed + 40) * 100;
```

**Use Case**: Temperature, humidity, light level

#### Strategy 2: Differential Encoding

**Concept**: Send differences instead of absolute values

```c
// Absolute encoding (16 bytes):
typedef struct {
    int16_t accel_x, accel_y, accel_z;  // 6 bytes
    int16_t gyro_x, gyro_y, gyro_z;     // 6 bytes
    uint32_t timestamp;                 // 4 bytes
} absolute_data_t;

// Differential encoding (9 bytes):
typedef struct {
    int8_t accel_dx, accel_dy, accel_dz;  // Difference from last
    int8_t gyro_dx, gyro_dy, gyro_dz;     // Difference from last
    uint8_t timestamp_delta;              // ms since last (0-255)
    uint16_t seq;                         // Sequence number
} differential_data_t;

// Encoder state
static absolute_data_t last_data;
static uint8_t seq = 0;

// Encode
differential_data_t encode(absolute_data_t current) {
    differential_data_t diff = {
        .accel_dx = (int8_t)((current.accel_x - last_data.accel_x) / 100),
        // ... other axes
        .timestamp_delta = (uint8_t)(current.timestamp - last_data.timestamp),
        .seq = seq++,
    };
    last_data = current;
    return diff;
}

// Decoder state
static absolute_data_t reconstructed;

// Decode
absolute_data_t decode(differential_data_t diff) {
    reconstructed.accel_x += diff.accel_dx * 100;
    // ... other axes
    reconstructed.timestamp += diff.timestamp_delta;
    return reconstructed;
}
```

**Advantage**: 9 bytes (1 segment) vs 16 bytes (2 segments)

**Disadvantage**: Packet loss corrupts subsequent packets (mitigation: periodic full frame)

#### Strategy 3: Bit Packing

**Concept**: Pack multiple values into bit fields

```c
// Unpacked (4 bytes):
struct {
    uint8_t button_a;     // 0 or 1 (wastes 7 bits)
    uint8_t button_b;     // 0 or 1
    uint8_t button_c;     // 0 or 1
    uint8_t mode;         // 0-3 (wastes 6 bits)
};

// Bit-packed (1 byte):
typedef struct {
    uint8_t button_a : 1;   // 1 bit
    uint8_t button_b : 1;   // 1 bit
    uint8_t button_c : 1;   // 1 bit
    uint8_t mode     : 2;   // 2 bits (0-3)
    uint8_t reserved : 3;   // 3 bits unused
} __attribute__((packed)) bitpacked_data_t;

// Usage
bitpacked_data_t data = {
    .button_a = 1,
    .button_b = 0,
    .button_c = 1,
    .mode = 2,
};
// Total: 1 byte instead of 4!
```

**Use Case**: Boolean flags, enum states, small integers

#### Strategy 4: Fixed-Point Arithmetic

**Concept**: Use integers to represent fractions

```c
// Floating-point (4 bytes):
float acceleration = 1.25;  // g

// Fixed-point Q8.8 (2 bytes):
// 8 bits integer, 8 bits fraction
int16_t accel_fixed = (int16_t)(1.25 * 256);  // = 320

// Decode
float accel_decoded = accel_fixed / 256.0f;  // = 1.25

// Math operations in fixed-point
int16_t a_fixed = 1.5 * 256;  // 384
int16_t b_fixed = 2.25 * 256; // 576
int16_t sum = a_fixed + b_fixed;  // 960
float result = sum / 256.0f;  // 3.75
```

**Advantage**: Smaller size, faster on devices without FPU

**Use Case**: Embedded systems, DSP applications

#### Strategy 5: Lossy Compression

**Concept**: Intentionally lose information for better compression

```c
// Original gyroscope data (high noise floor)
int16_t gyro_raw = 245;  // dps (noise ±5 dps)

// Apply dead zone
int16_t gyro_filtered;
if (abs(gyro_raw) < 10) {
    gyro_filtered = 0;  // Ignore small values (noise)
} else {
    gyro_filtered = gyro_raw;
}

// Quantize to 10 dps steps
int8_t gyro_compressed = (int8_t)(gyro_filtered / 10);
// 245 → 24 (represents 240 dps)
```

**Use Case**: Sensor data with known noise characteristics

**Study Exercise**:
1. Design a compression scheme for GPS (lat/lon/alt)
2. Implement differential encoding with periodic full frames
3. Compare compressed vs uncompressed data size for 1000 samples

---

## Debugging Techniques

### 1. Enable Verbose Logging

**ESP-IDF Log Levels**:
```c
// Set log level for specific tag
esp_log_level_set("BLE_MESH", ESP_LOG_DEBUG);
esp_log_level_set("*", ESP_LOG_INFO);  // All other tags
```

**In sdkconfig**:
```
CONFIG_LOG_DEFAULT_LEVEL_DEBUG=y
CONFIG_BLE_MESH_DEBUG=y
CONFIG_BLE_MESH_DEBUG_NET=y
CONFIG_BLE_MESH_DEBUG_TRANS=y
CONFIG_BLE_MESH_DEBUG_ACCESS=y
```

### 2. Monitor Buffer Usage

```c
void print_buffer_stats(void) {
    uint16_t net_buf_count = esp_ble_mesh_get_net_buf_count();
    ESP_LOGI(TAG, "Network buffers in use: %d / %d",
             CONFIG_BLE_MESH_ADV_BUF_COUNT - net_buf_count,
             CONFIG_BLE_MESH_ADV_BUF_COUNT);
}

// Call periodically
xTaskCreate(monitor_task, "monitor", 2048, NULL, 1, NULL);
```

### 3. Trace Message Flow

**Add logging to callbacks**:
```c
static void mesh_generic_server_cb(esp_ble_mesh_generic_server_cb_event_t event,
                                    esp_ble_mesh_generic_server_cb_param_t *param)
{
    ESP_LOGI(TAG, "→ Generic server event: %d", event);
    ESP_LOGI(TAG, "  Opcode: 0x%04x", param->ctx.recv_op);
    ESP_LOGI(TAG, "  Src: 0x%04x", param->ctx.addr);
    ESP_LOGI(TAG, "  Dst: 0x%04x", param->ctx.recv_dst);

    // Rest of callback...
}
```

### 4. Use Wireshark + nRF Sniffer

**Setup**:
1. Get Nordic nRF52840 Dongle
2. Flash sniffer firmware
3. Install Wireshark with BLE plugin
4. Capture BLE advertisements
5. Analyze mesh packets

**What You'll See**:
- Unprovisioned device beacons
- Provisioning messages
- Encrypted mesh messages
- Retransmissions

### 5. Measure Timing

```c
uint32_t start = esp_timer_get_time();  // microseconds

publish_data();

uint32_t elapsed = esp_timer_get_time() - start;
ESP_LOGI(TAG, "Publish took %lu us", elapsed);
```

### 6. Check Provisioning State

```c
bool is_provisioned = esp_ble_mesh_node_is_provisioned();
ESP_LOGI(TAG, "Provisioned: %s", is_provisioned ? "YES" : "NO");

if (is_provisioned) {
    uint16_t primary_addr = esp_ble_mesh_get_primary_element_address();
    ESP_LOGI(TAG, "My address: 0x%04x", primary_addr);
}
```

### 7. Test Tools

**ESP-IDF Provisioner Tool**:
```bash
# Provision a node manually
esp-ble-mesh-provisioner --scan --provision --uuid 0xdddd...
```

**nRF Mesh Mobile App**:
- Provision nodes from smartphone
- Send commands
- View network topology

---

## Conclusion

You now have a comprehensive guide to studying BLE Mesh through this codebase!

### Next Steps

1. **Beginner**: Build a simple LED controller (1 provisioner + 1 node)
2. **Intermediate**: Add sensor data collection (temperature, humidity)
3. **Advanced**: Build a multi-node IMU motion capture system

### Resources

- **ESP-IDF BLE Mesh Guide**: https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/esp-ble-mesh/ble-mesh-index.html
- **Bluetooth Mesh Spec**: https://www.bluetooth.com/specifications/specs/mesh-protocol/
- **This Codebase**: Read the comments! Every file is heavily annotated.

### Community

Questions? Open an issue on GitHub or consult the ESP32 forums.

---

**Happy Learning!** 🎓
