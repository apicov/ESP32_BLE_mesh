# BLE Mesh Publish/Subscribe System Explained

## The Big Question: Who Receives Published Messages?

When a node **publishes** a message, **who receives it depends on the PUBLISH ADDRESS** configured for that model.

## Understanding Addresses in BLE Mesh

### Address Types

```
┌─────────────────┬──────────────┬─────────────────────────────────────┐
│ Address Type    │ Range        │ Who Receives?                       │
├─────────────────┼──────────────┼─────────────────────────────────────┤
│ Unassigned      │ 0x0000       │ Nobody (invalid)                    │
│ Unicast         │ 0x0001-0x7FFF│ ONE specific device                 │
│ Virtual         │ 0x8000-0xBFFF│ Devices subscribed to UUID          │
│ Group           │ 0xC000-0xFEFF│ ALL devices subscribed to group     │
│ All Nodes       │ 0xFFFF       │ EVERY device in the network         │
└─────────────────┴──────────────┴─────────────────────────────────────┘
```

### Example Network

```
        Provisioner (0x0001)
               ┌─┐
               │ │ ← Has Sensor Client model
               └┬┘   (receives sensor data)
                │
    ┌───────────┼───────────┐
    │           │           │
  ┌─┴─┐       ┌─┴─┐       ┌─┴─┐
  │   │       │   │       │   │
  └─┬─┘       └─┬─┘       └─┬─┘
  0x0010      0x0011      0x0012
  IMU Node    Light       Thermostat
  (Sensor)    (OnOff)     (Sensor)
```

## How Publishing Works: Step by Step

### Scenario 1: Your IMU Node Publishing to Provisioner

```c
// On the IMU node (0x0010):
// During provisioning, the provisioner configures:
//   Publication Address = 0x0001 (provisioner's unicast address)

mesh_model_publish_sensor(0, SENSOR_ACCEL_X);
```

**What happens:**

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. Node 0x0010 builds message:                                 │
│    [MPID: 09 01 50] [Data: 50 00 00 00]                        │
├─────────────────────────────────────────────────────────────────┤
│ 2. Mesh stack wraps it:                                        │
│    Network: src=0x0010, dst=0x0001, TTL=7                      │
│    Access:  opcode=0x52 (SENSOR_STATUS)                        │
├─────────────────────────────────────────────────────────────────┤
│ 3. Encrypts with AppKey (only devices with AppKey can decrypt) │
├─────────────────────────────────────────────────────────────────┤
│ 4. Broadcasts as BLE advertisement                             │
│    "Here's a message for 0x0001"                               │
├─────────────────────────────────────────────────────────────────┤
│ 5. ALL nearby devices receive the advertisement, but:          │
│    ✅ Provisioner (0x0001) - "This is for me!" → decrypts      │
│    ❌ Light (0x0011) - "Not for me" → ignores                  │
│    ❌ Thermostat (0x0012) - "Not for me" → ignores             │
└─────────────────────────────────────────────────────────────────┘
```

**Result:** Only provisioner (0x0001) processes the message.

### Scenario 2: Broadcasting to a Group

Imagine we configure the IMU node to publish to a **GROUP** address instead:

```c
// Provisioner configures during MODEL_PUB_SET:
//   Publication Address = 0xC001 (group address for "All Displays")
```

Now multiple devices can subscribe:

```
┌──────────────────────────────────────────────────────────────┐
│ Provisioner subscribes to 0xC001                            │
│   esp_ble_mesh_cfg_client_model_sub_add(0xC001)             │
├──────────────────────────────────────────────────────────────┤
│ Phone App also subscribes to 0xC001                         │
│   (if it's part of the mesh network)                        │
├──────────────────────────────────────────────────────────────┤
│ Smart Display (0x0013) subscribes to 0xC001                 │
└──────────────────────────────────────────────────────────────┘
```

When IMU node publishes:

```
IMU (0x0010) publishes sensor data
         ↓
    Broadcast to group 0xC001
         ↓
    ┌────┴────┬─────────┬──────────┐
    ↓         ↓         ↓          ↓
Provisioner  Phone   Display   Light (not subscribed)
  ✅ Receives ✅ Receives ✅ Receives ❌ Ignores
```

## Your Question: What if a New Node with Different Model is Added?

### Case 1: Node with DIFFERENT Model Type

```
Existing: IMU Node (Sensor Server model)
New:      Light (Generic OnOff Server model)
```

**Can the Light receive IMU sensor data?**

```
┌─────────────────────────────────────────────────────────────┐
│ Technically: YES (if subscribed to the address)             │
│ Practically: NO (it won't understand the data)              │
└─────────────────────────────────────────────────────────────┘
```

**Why?**

```
IMU publishes:
  Opcode: 0x52 (SENSOR_STATUS)
  Data: 09 01 50 50 00 00 00

Light receives:
  ✅ Can decrypt (has AppKey)
  ✅ Can see opcode 0x52
  ❌ Doesn't have Sensor Client model to parse it
  ❌ Will ignore (no handler for opcode 0x52)
```

The Light has:
- ✅ Generic OnOff **Server** (receives OnOff commands)
- ❌ **NO Sensor Client** (cannot process sensor data)

### Case 2: Node with MATCHING Client Model

```
Existing: IMU Node (Sensor Server model)
New:      Smart Display (Sensor Client model)
```

**Can the Display receive IMU sensor data?**

```
┌─────────────────────────────────────────────────────────────┐
│ YES! If configured correctly:                               │
│ 1. Display has Sensor Client model                         │
│ 2. Display subscribes to IMU's publish address             │
│ 3. Display can parse SENSOR_STATUS messages                │
└─────────────────────────────────────────────────────────────┘
```

**Setup required:**

```c
// On Smart Display (during provisioning):
// 1. Provisioner finds it has Sensor Client model
// 2. Provisioner binds AppKey to Sensor Client
// 3. Provisioner subscribes it to 0xC001 (or 0x0001)

esp_ble_mesh_cfg_client_model_sub_add(
    display_addr,           // 0x0013
    element_addr,           // 0x0013 (first element)
    SENSOR_CLIENT_MODEL_ID, // Model to subscribe
    0xC001                  // Group address to listen to
);
```

Now the Display will receive and understand sensor data!

## The Model Matching Rule

```
┌──────────────────────────────────────────────────────────────┐
│                    MODEL COMPATIBILITY                        │
├──────────────────────────────────────────────────────────────┤
│  Server Model          ←→  Client Model                      │
│  ─────────────────────────────────────────────────────────── │
│  Sensor Server         ←→  Sensor Client        ✅ Match     │
│  Generic OnOff Server  ←→  Generic OnOff Client ✅ Match     │
│  Sensor Server         ←→  Generic OnOff Client ❌ No Match  │
└──────────────────────────────────────────────────────────────┘
```

**Key Point:** A device can only **understand** messages from models it has the **CLIENT** for.

## Your Current Setup

```c
// Provisioner (0x0001)
Models:
  ✅ Sensor Client         → Can receive Sensor Server messages
  ✅ Generic OnOff Client  → Can receive OnOff Server messages
  ✅ Config Client         → Can configure other nodes

// IMU Node (0x0010)
Models:
  ✅ Sensor Server         → Publishes sensor data
  ❌ No Sensor Client      → CANNOT receive sensor data from others
```

**Result:**
- Provisioner ← IMU data ✅ (has Sensor Client)
- IMU ← Provisioner data ❌ (no matching client)

## Complete Message Flow Example

### Setup:
```
Devices:
  - Provisioner (0x0001): Sensor Client, OnOff Client
  - IMU #1 (0x0010): Sensor Server
  - IMU #2 (0x0011): Sensor Server
  - Light (0x0012): OnOff Server

Configuration:
  - IMU #1 publishes to: 0xC001 (group "All Sensors")
  - IMU #2 publishes to: 0xC001 (group "All Sensors")
  - Light publishes to: 0x0001 (provisioner)

  - Provisioner subscribes to: 0xC001
```

### What Happens:

```
┌─────────────────────────────────────────────────────────────┐
│ 1. IMU #1 publishes Accel X = 80                           │
│    Message: dst=0xC001, opcode=0x52, data=[IMU1 data]      │
│                                                             │
│    ✅ Provisioner receives (subscribed to 0xC001)          │
│       → Has Sensor Client → Parses successfully            │
│                                                             │
│    ❌ IMU #2 ignores (no Sensor Client model)              │
│    ❌ Light ignores (no Sensor Client model)               │
├─────────────────────────────────────────────────────────────┤
│ 2. IMU #2 publishes Accel X = 120                          │
│    Message: dst=0xC001, opcode=0x52, data=[IMU2 data]      │
│                                                             │
│    ✅ Provisioner receives (subscribed to 0xC001)          │
│       → Sees different src=0x0011 → Knows it's from IMU #2 │
│                                                             │
│    ❌ IMU #1 ignores (no Sensor Client model)              │
│    ❌ Light ignores (no Sensor Client model)               │
├─────────────────────────────────────────────────────────────┤
│ 3. Light publishes OnOff = 1 (turned on)                   │
│    Message: dst=0x0001, opcode=0x8204, data=[state=1]      │
│                                                             │
│    ✅ Provisioner receives (unicast to 0x0001)             │
│       → Has OnOff Client → Parses successfully             │
│                                                             │
│    ❌ IMU #1 ignores (not for 0x0010)                      │
│    ❌ IMU #2 ignores (not for 0x0011)                      │
└─────────────────────────────────────────────────────────────┘
```

## How to Add a New Node That Can Receive Sensor Data

Let's say you want to add a **Smart Display** that shows IMU data:

### Step 1: Node Must Have Sensor Client Model

```c
// In your display node code:
static esp_ble_mesh_model_t root_models[] = {
    ESP_BLE_MESH_MODEL_CFG_SRV(&config_server),
    ESP_BLE_MESH_MODEL_SENSOR_CLI(&sensor_client_pub, &sensor_client),  // ← Add this!
};
```

### Step 2: Provisioner Configures Subscription

```c
// After provisioning the display (0x0013):

// 1. Bind AppKey to Sensor Client
esp_ble_mesh_cfg_client_model_app_bind(
    0x0013,                // Display address
    0,                     // NetKey index
    0,                     // AppKey index
    0x0013,                // Element address
    ESP_BLE_MESH_MODEL_ID_SENSOR_CLI  // Sensor Client model
);

// 2. Subscribe to group address where IMU publishes
esp_ble_mesh_cfg_client_model_sub_add(
    0x0013,                // Display address
    0x0013,                // Element address
    0xC001,                // Group address (where IMU publishes)
    ESP_BLE_MESH_MODEL_ID_SENSOR_CLI
);
```

### Step 3: Display Receives Data

```c
// Display's sensor client callback:
void sensor_client_cb(esp_ble_mesh_sensor_client_cb_event_t event,
                     esp_ble_mesh_sensor_client_cb_param_t *param)
{
    if (event == ESP_BLE_MESH_SENSOR_CLIENT_PUBLISH_EVT) {
        // IMU data received!
        uint16_t src_addr = param->params->ctx.addr;  // 0x0010 or 0x0011

        // Parse sensor data (same code as provisioner)
        struct net_buf_simple *buf = param->status_cb.sensor_status.marshalled_sensor_data;
        // ... parse MPID and extract value ...

        // Update display with IMU data
        display_imu_value(property_id, value);
    }
}
```

## Summary: The Three Requirements

For a node to receive messages:

```
┌──────────────────────────────────────────────────────────────┐
│ 1. ✅ Must have matching CLIENT model                        │
│    (Sensor Client to receive Sensor Server messages)         │
├──────────────────────────────────────────────────────────────┤
│ 2. ✅ Must be subscribed to the publish address               │
│    (or message sent to its unicast address)                  │
├──────────────────────────────────────────────────────────────┤
│ 3. ✅ Must have the AppKey to decrypt the message             │
│    (configured during provisioning)                          │
└──────────────────────────────────────────────────────────────┘
```

**All three must be true, or the message is ignored!**

## Quick Reference

| Scenario | Can Receive? | Why? |
|----------|-------------|------|
| Provisioner ← IMU sensor data | ✅ YES | Has Sensor Client, subscribed (unicast 0x0001) |
| Light ← IMU sensor data | ❌ NO | No Sensor Client model |
| Display ← IMU sensor data | ⚠️ MAYBE | If has Sensor Client AND subscribed |
| IMU #1 ← IMU #2 sensor data | ❌ NO | No Sensor Client model (only Server) |
| Any node ← OnOff commands | ⚠️ MAYBE | Only if has OnOff Server model |

---

**The key insight:** BLE Mesh uses **address filtering** (who to send to) AND **model filtering** (what message types to process). Both must match for successful communication!
