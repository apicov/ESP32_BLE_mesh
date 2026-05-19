# BLE Mesh Provisioner - Educational Guide

This document provides a comprehensive educational overview of how BLE Mesh works in this provisioner implementation.

## Table of Contents
1. [BLE Mesh Architecture](#ble-mesh-architecture)
2. [Key Structures](#key-structures)
3. [Provisioning Flow](#provisioning-flow)
4. [Configuration Flow](#configuration-flow)
5. [Message Exchange](#message-exchange)
6. [Security Model](#security-model)

---

## BLE Mesh Architecture

### Layer Stack (Bottom to Top):

```
┌─────────────────────────────────────┐
│   Application Layer                 │  ← Your code (main.c)
├─────────────────────────────────────┤
│   Access Layer (Models)             │  ← Generic OnOff, Config models
├─────────────────────────────────────┤
│   Transport Layer                   │  ← Segmentation, reassembly
├─────────────────────────────────────┤
│   Network Layer                     │  ← Relay, routing, encryption
├─────────────────────────────────────┤
│   Bearer Layer (ADV/GATT)           │  ← BLE advertisements or GATT
├─────────────────────────────────────┤
│   Bluetooth LE                      │  ← Radio, MAC
└─────────────────────────────────────┘
```

### Component Responsibilities:

**Bearer Layer:**
- Uses BLE advertisements (ADV bearer) or GATT connections (GATT bearer)
- ADV: Broadcasts messages, anyone can receive
- GATT: Point-to-point connection, more reliable

**Network Layer:**
- Encrypts with Network Key (NetKey)
- Adds network headers (source, destination, TTL)
- Handles message relaying between nodes
- TTL (Time To Live): Decrements on each hop, prevents infinite loops

**Transport Layer:**
- Segments large messages into smaller packets
- Reassembles received segments
- Adds sequence numbers for ordering

**Access Layer:**
- Contains Models (functionality definitions)
- Encrypts with Application Key (AppKey)
- Handles opcodes (operation codes like "turn on")

---

## Key Structures

### 1. Composition Data (`esp_ble_mesh_comp_t`)

Describes what the node can do:

```c
static esp_ble_mesh_comp_t composition = {
    .cid = CID_ESP,              // Company ID (ESP32 = 0x02E5)
    .element_count = 1,          // How many elements this node has
    .elements = elements,        // Array of element definitions
};
```

**What it means:**
- Like a "resume" for the node
- Tells other nodes: "I have 1 element with these models"
- Retrieved during configuration phase

### 2. Elements (`esp_ble_mesh_elem_t`)

Addressable entities within a node:

```c
static esp_ble_mesh_elem_t elements[] = {
    ESP_BLE_MESH_ELEMENT(0,           // Location (0 = main)
                        root_models,  // Models in this element
                        ESP_BLE_MESH_MODEL_NONE)
};
```

**Example:**
- A ceiling fan might have 2 elements:
  - Element 0: Fan motor (Generic Level model)
  - Element 1: Light (Generic OnOff model)
- Each element gets its own unicast address

### 3. Models

Define functionality:

```c
static esp_ble_mesh_model_t root_models[] = {
    ESP_BLE_MESH_MODEL_CFG_SRV(&config_server),    // Configuration Server
    ESP_BLE_MESH_MODEL_CFG_CLI(&config_client),    // Configuration Client
    ESP_BLE_MESH_MODEL_GEN_ONOFF_CLI(NULL, &onoff_client), // Generic OnOff Client
};
```

**Model Types:**
- **Server Models**: Provide state (e.g., Light is ON/OFF)
- **Client Models**: Control servers (e.g., Switch controls Light)

**Standard Models:**
- Generic OnOff: Simple ON/OFF control
- Generic Level: Variable control (0-65535, like dimming)
- Sensor: Read sensor data
- Configuration: Network setup/management

### 4. Provision Structure (`esp_ble_mesh_prov_t`)

Provisioning parameters:

```c
provision = {
    .uuid = dev_uuid,                    // Our unique ID (16 bytes)
    .prov_uuid = dev_uuid,               // Provisioner's UUID
    .prov_unicast_addr = 0x0001,        // Our address
    .prov_start_address = 0x0005,       // Where to start assigning addresses
};
```

**Dual Role:**
- `.uuid`: When acting as a NODE (can be provisioned by others)
- `.prov_uuid`: When acting as a PROVISIONER

---

## Provisioning Flow

### Step-by-Step Process:

```
UNPROVISIONED DEVICE                    PROVISIONER
     │                                       │
     │  1. Advertise UUID beacon             │
     │──────────────────────────────────────>│
     │                                       │ 2. Check UUID match
     │                                       │    (matches 0xdddd prefix?)
     │                                       │
     │  3. Provision Invite                  │
     │<──────────────────────────────────────│
     │                                       │
     │  4. Exchange Capabilities             │
     │<─────────────────────────────────────>│
     │     (OOB methods, algorithms)         │
     │                                       │
     │  5. Public Key Exchange               │
     │<─────────────────────────────────────>│
     │     (ECDH for secure channel)         │
     │                                       │
     │  6. Authentication                    │
     │<─────────────────────────────────────>│
     │     (Optional OOB input)              │
     │                                       │
     │  7. Provisioning Data                 │
     │<──────────────────────────────────────│
     │     NetKey + Unicast Address + IV     │
     │                                       │
     │  8. Provisioning Complete             │
     │──────────────────────────────────────>│
     │                                       │
  NOW A MESH NODE!                     STARTS CONFIGURATION
```

### Code Path:

1. **Device Found:**
```c
// In ble_mesh_callbacks.c
ESP_BLE_MESH_PROVISIONER_RECV_UNPROV_ADV_PKT_EVT
└─> recv_unprov_adv_pkt()
    └─> esp_ble_mesh_provisioner_add_unprov_dev()
        // Flags: RM_AFTER_PROV | START_NOW | FLUSHABLE
```

2. **Provisioning Complete:**
```c
ESP_BLE_MESH_PROVISIONER_PROV_COMPLETE_EVT
└─> prov_complete()
    ├─> Set node name ("NODE-0", "NODE-1", etc.)
    ├─> Store node info in storage
    └─> Request composition data
```

---

## Configuration Flow

After provisioning, the node must be configured:

```
PROVISIONED NODE                        PROVISIONER
     │                                       │
     │  1. Get Composition Data              │
     │<──────────────────────────────────────│
     │                                       │
     │  2. Composition Data Status           │
     │──────────────────────────────────────>│
     │     (List of elements & models)       │
     │                                       │
     │  3. Add Application Key               │
     │<──────────────────────────────────────│
     │     AppKey encrypted with DevKey      │
     │                                       │
     │  4. AppKey Status (Success)           │
     │──────────────────────────────────────>│
     │                                       │
     │  5. Bind AppKey to Model              │
     │<──────────────────────────────────────│
     │     "Use AppKey[0] for GenOnOff model"│
     │                                       │
     │  6. Model App Bind Status             │
     │──────────────────────────────────────>│
     │                                       │
     │  7. Get Current OnOff State           │
     │<──────────────────────────────────────│
     │                                       │
     │  8. OnOff Status                      │
     │──────────────────────────────────────>│
     │                                       │
  CONFIGURATION COMPLETE!              CAN NOW CONTROL NODE
```

### Code Path:

1. **Get Composition Data:**
```c
// In mesh_config_client_cb()
ESP_BLE_MESH_CFG_CLIENT_GET_STATE_EVT
└─> Received composition data
    └─> Send APP_KEY_ADD message
```

2. **AppKey Added:**
```c
ESP_BLE_MESH_CFG_CLIENT_SET_STATE_EVT (APP_KEY_ADD)
└─> Send MODEL_APP_BIND message
    // Bind AppKey to Generic OnOff Server model
```

3. **Model Bound:**
```c
ESP_BLE_MESH_CFG_CLIENT_SET_STATE_EVT (MODEL_APP_BIND)
└─> Send Generic OnOff GET
    // Read initial state
```

---

## Message Exchange

### Generic OnOff Control Example:

```
PROVISIONER (Client)                    LIGHT NODE (Server)
     │                                       │
     │  1. Generic OnOff SET (ON)            │
     │──────────────────────────────────────>│
     │     Encrypted with AppKey             │
     │     Unicast to 0x0005                 │
     │                                       │
     │                                       │ 2. Decrypt message
     │                                       │    Check AppKey valid
     │                                       │    Turn light ON
     │                                       │
     │  3. Generic OnOff STATUS (ON)         │
     │<──────────────────────────────────────│
     │     Confirms new state                │
     │                                       │
```

### Message Structure:

```
┌──────────────────────────────────────────┐
│ Network PDU (encrypted with NetKey)      │
│  ┌────────────────────────────────────┐  │
│  │ Network Header                     │  │
│  │  - NID (NetKey ID)                 │  │
│  │  - CTL (Control/Access msg)        │  │
│  │  - TTL (Time To Live)              │  │
│  │  - SEQ (Sequence Number)           │  │
│  │  - SRC (Source Address)            │  │
│  │  - DST (Destination Address)       │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │ Lower Transport PDU                │  │
│  │  - Segmentation info (if needed)   │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │ Upper Transport PDU                │  │
│  │  (encrypted with AppKey)           │  │
│  │  ┌──────────────────────────────┐  │  │
│  │  │ Access Payload               │  │  │
│  │  │  - Opcode (e.g., OnOff SET)  │  │  │
│  │  │  - Parameters (ON/OFF, TID)  │  │  │
│  │  └──────────────────────────────┘  │  │
│  └────────────────────────────────────┘  │
│  ┌────────────────────────────────────┐  │
│  │ MIC (Message Integrity Check)      │  │
│  └────────────────────────────────────┘  │
└──────────────────────────────────────────┘
```

### Opcodes:

Common opcodes used in this provisioner:

```c
// Configuration Model
ESP_BLE_MESH_MODEL_OP_COMPOSITION_DATA_GET  = 0x8008  // Get node capabilities
ESP_BLE_MESH_MODEL_OP_APP_KEY_ADD           = 0x00    // Add application key
ESP_BLE_MESH_MODEL_OP_MODEL_APP_BIND        = 0x803D  // Bind key to model

// Generic OnOff Model
ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_GET         = 0x8201  // Read current state
ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_SET         = 0x8202  // Set state (with ack)
ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_SET_UNACK   = 0x8203  // Set state (no ack)
ESP_BLE_MESH_MODEL_OP_GEN_ONOFF_STATUS      = 0x8204  // Response message
```

---

## Security Model

### Three-Layer Encryption:

```
Application Message: "Turn light ON"
        │
        ▼
┌───────────────────────────────────┐
│ Access Layer Encryption           │ ← AppKey
│ Adds: AID (AppKey ID), MIC       │
└───────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────┐
│ Transport Layer                   │ ← DevKey (for config only)
│ Adds: Sequence number             │
└───────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────┐
│ Network Layer Encryption          │ ← NetKey
│ Adds: NID, Network MIC, Obfuscate │
└───────────────────────────────────┘
        │
        ▼
   BLE Advertisement
```

### Key Types:

**1. Network Key (NetKey):**
- Shared by all nodes in the network
- Encrypts at network layer
- Allows any node to relay messages
- Can have multiple NetKeys (subnets)

**2. Application Key (AppKey):**
- Shared by nodes that need to communicate
- Encrypts actual message content
- Different apps can have different AppKeys
- Example: Lights use AppKey[0], Sensors use AppKey[1]

**3. Device Key (DevKey):**
- Unique to each device
- Used ONLY for configuration messages
- Generated during provisioning
- Never changes

### Example Key Usage:

```c
// Scenario: Turn on a light

// 1. Create message
Generic OnOff SET = { opcode: 0x8202, onoff: 1, tid: 0 }

// 2. Encrypt with AppKey (Access Layer)
encrypted_payload = AES_CCM(message, AppKey, AID)

// 3. Add transport header
transport_pdu = { seq_num: 12345, encrypted_payload }

// 4. Encrypt with NetKey (Network Layer)
network_pdu = AES_CCM(transport_pdu, NetKey, NID)
+ obfuscate(src, dst, seq_num)

// 5. Transmit as BLE advertisement
```

### Replay Protection:

- **Sequence Number:** Increments with each message
- **IV Index:** Changes periodically (weeks/months)
- Nodes reject messages with old sequence numbers
- Prevents attackers from replaying captured messages

---

## Additional Resources

**Bluetooth SIG Specifications:**
- [Mesh Profile 1.0.1](https://www.bluetooth.com/specifications/specs/mesh-profile-1-0-1/)
- [Mesh Model 1.0.1](https://www.bluetooth.com/specifications/specs/mesh-model-1-0-1/)

**ESP-IDF Documentation:**
- [ESP-BLE-MESH Documentation](https://docs.espressif.com/projects/esp-idf/en/latest/esp32/api-guides/esp-ble-mesh/ble-mesh-index.html)

**Learning Path:**
1. Read this LEARNING.md file
2. Study the header file comments (ble_mesh_provisioner.h)
3. Trace through ble_mesh_callbacks.c to see event flow
4. Experiment with provisioning a real device
5. Read the Bluetooth SIG specification for deep dive

---

## Quick Reference

### Common Tasks:

**Provision a device:**
1. Device advertises with UUID starting 0xdddd
2. Provisioner automatically provisions it
3. Assigns address 0x0005 (or next available)
4. Configures with AppKey
5. Ready to control!

**Control a light:**
```c
provisioner_send_onoff(0x0005, true);   // Turn ON
provisioner_send_onoff(0x0005, false);  // Turn OFF
```

**Check network:**
```c
uint16_t count = provisioner_get_node_count();
ESP_LOGI("MESH", "Network has %d nodes", count);
```

### Troubleshooting:

**Device won't provision:**
- Check UUID prefix matches (0xdddd)
- Verify device is in unprovisioned state
- Check Bluetooth is enabled on both sides

**Can't control device:**
- Ensure device is provisioned (check logs)
- Verify correct unicast address
- Check AppKey is bound to model
- Confirm device has Generic OnOff Server model

**Messages not received:**
- Check TTL value (default=3 hops)
- Verify network key matches
- Check message encryption
- Look for "timeout" events

---

*End of Educational Guide*
