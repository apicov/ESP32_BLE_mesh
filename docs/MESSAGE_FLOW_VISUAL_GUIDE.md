# BLE Mesh Message Flow: Complete Visual Guide

## Your Question Answered: Who Receives Published Messages?

**Short Answer:** Whoever is configured in the `publish_addr` during provisioning!

---

## The Complete Flow: From Sensor Reading to Provisioner Reception

```
┌─────────────────────────────────────────────────────────────────────┐
│                    STEP 1: PROVISIONING & CONFIGURATION             │
└─────────────────────────────────────────────────────────────────────┘

Provisioner (0x0001)                           IMU Node (0x0010)
     │                                                 │
     │  1. Provision (give NetKey, address)           │
     ├────────────────────────────────────────────────>│
     │                                                 │ Node gets:
     │                                                 │ • NetKey (network encryption)
     │                                                 │ • Address: 0x0010
     │                                                 │
     │  2. Add AppKey (app-level encryption)          │
     ├────────────────────────────────────────────────>│
     │                                                 │ Node gets:
     │                                                 │ • AppKey index 0
     │                                                 │
     │  3. Bind AppKey to Sensor Server Model         │
     ├────────────────────────────────────────────────>│
     │                                                 │ Sensor Server now:
     │                                                 │ • Can use AppKey
     │                                                 │ • Can send encrypted messages
     │                                                 │
     │  4. ⭐ MODEL_PUB_SET ⭐                         │
     │     publish_addr = 0x0001 (provisioner)        │
     ├────────────────────────────────────────────────>│
     │                                                 │ Sensor Server now knows:
     │                                                 │ • publish_addr = 0x0001 ⭐
     │                                                 │ • publish_ttl = 7
     │                                                 │ • publish_app_idx = 0
     │                                                 │
     │  Configuration Complete!                       │ Ready to publish!
     │                                                 │

┌─────────────────────────────────────────────────────────────────────┐
│                    STEP 2: PUBLISHING SENSOR DATA                   │
└─────────────────────────────────────────────────────────────────────┘

IMU Node (0x0010)
     │
     │  App calls: mesh_model_publish_sensor(0, SENSOR_ACCEL_X)
     │
     ├─> 1. Read sensor via callback
     │      → read_accel_x() returns 80 (mg)
     │
     ├─> 2. Build MPID + Data
     │      → [09 01 50] [50 00 00 00]
     │        │         │
     │        MPID      Data (80 in little-endian)
     │
     ├─> 3. Build message context
     │      → dst = 0x0001 (from publish_addr!) ⭐
     │      → TTL = 7
     │      → AppKey index = 0
     │
     ├─> 4. Call esp_ble_mesh_server_model_send_msg()
     │
     ├─> 5. BLE Mesh Stack Processing:
     │      a. Access Layer:
     │         [Opcode: 0x52] [09 01 50 50 00 00 00]
     │         Encrypt with AppKey
     │
     │      b. Transport Layer:
     │         Add transport headers (no segmentation - message small)
     │
     │      c. Network Layer:
     │         [Src: 0x0010] [Dst: 0x0001] [TTL: 7] [Encrypted payload]
     │         Encrypt with NetKey
     │
     │      d. Bearer Layer:
     │         Transmit as BLE advertisement packet(s)
     │
     └─> 6. ⚡ BROADCAST over BLE ⚡

┌─────────────────────────────────────────────────────────────────────┐
│                    STEP 3: WHO RECEIVES THE BROADCAST?              │
└─────────────────────────────────────────────────────────────────────┘

           ⚡ BLE Advertisement: "Message for 0x0001" ⚡
                              │
          ┌───────────────────┼───────────────────┐
          │                   │                   │
          ↓                   ↓                   ↓
    Provisioner          Light (0x0011)    Thermostat (0x0012)
     (0x0001)            (OnOff Server)     (Sensor Server)
          │                   │                   │
          │                   │                   │
    ✅ dst=0x0001        ❌ dst≠0x0011        ❌ dst≠0x0012
    This is for me!      Not for me          Not for me
          │              Ignore               Ignore
          │
          ↓
    Has NetKey? ✅
    Decrypt network layer
          │
          ↓
    Has AppKey? ✅
    Decrypt access layer
          │
          ↓
    Opcode = 0x52 (SENSOR_STATUS)
    Has Sensor Client? ✅
          │
          ↓
    Parse MPID: property_id=0x5001, len=4
    Extract data: value=80
          │
          ↓
    📊 Sensor 0x5001 = 80 mg (from 0x0010)

    Forward to MQTT/WiFi!

┌─────────────────────────────────────────────────────────────────────┐
│         ALTERNATIVE: Publishing to a GROUP ADDRESS (0xC001)         │
└─────────────────────────────────────────────────────────────────────┘

If we configured: publish_addr = 0xC001 instead of 0x0001

During Provisioning:
  set_state.model_pub_set.publish_addr = 0xC001;  // Group address


           ⚡ BLE Advertisement: "Message for 0xC001" ⚡
                              │
          ┌───────────────────┼───────────────────────┐
          │                   │                       │
          ↓                   ↓                       ↓
    Provisioner         Display (0x0013)        Light (0x0011)
     (0x0001)          (Sensor Client)         (OnOff Server)
          │                   │                       │
    Subscribed to        Subscribed to          NOT subscribed
    0xC001? ✅          0xC001? ✅              to 0xC001 ❌
          │                   │                  Ignores
          ↓                   ↓
    Has Sensor Client? ✅   Has Sensor Client? ✅
          │                   │
          ↓                   ↓
    ✅ Receives data    ✅ Receives data
    Forward to MQTT     Update display


HOW TO SUBSCRIBE A NODE TO GROUP ADDRESS:
──────────────────────────────────────────

// On provisioner, after provisioning Display (0x0013):

esp_ble_mesh_cfg_client_model_sub_add(
    0x0013,                            // Display's address
    0x0013,                            // Element address
    0xC001,                            // Group to subscribe to
    ESP_BLE_MESH_MODEL_ID_SENSOR_CLI   // Which model subscribes
);

// Now Display at 0x0013 will receive all messages to 0xC001!

┌─────────────────────────────────────────────────────────────────────┐
│              WHAT IF A NEW NODE WITH DIFFERENT MODEL?               │
└─────────────────────────────────────────────────────────────────────┘

Scenario: Add a Light (0x0011) with OnOff Server (no Sensor Client)

           ⚡ BLE Advertisement: Sensor data to 0xC001 ⚡
                              │
          ┌───────────────────┼───────────────────┐
          │                   │                   │
          ↓                   ↓                   ↓
    Provisioner         Display (0x0013)    Light (0x0011)
   Sensor Client       Sensor Client       OnOff Server
          │                   │                   │
    Subscribed? ✅        Subscribed? ✅      Subscribed? ✅
          │                   │               (Let's say yes)
          ↓                   ↓                   ↓
    Decrypt ✅            Decrypt ✅          Decrypt ✅
    Opcode 0x52           Opcode 0x52         Opcode 0x52
          │                   │                   │
    Has Sensor            Has Sensor          Has Sensor
    Client? ✅            Client? ✅          Client? ❌
          │                   │                   │
          ↓                   ↓                   ↓
    ✅ Parse &            ✅ Parse &          ❌ No handler
    Process              Process              for 0x52
                                              Ignores!


THE LIGHT CANNOT UNDERSTAND SENSOR DATA BECAUSE:
─────────────────────────────────────────────────
1. ❌ Light has OnOff Server model (responds to OnOff commands)
2. ❌ Light does NOT have Sensor Client model
3. ❌ Without Sensor Client, it cannot parse SENSOR_STATUS (0x52)
4. ✅ Light CAN decrypt the message (has keys)
5. ✅ Light CAN receive the broadcast (if subscribed)
6. ❌ But it has NO CODE to process opcode 0x52


WHAT MODELS NEED TO MATCH:
───────────────────────────

┌─────────────────────────┬──────────────────────────┐
│ Server Model (Sender)   │ Client Model (Receiver)  │
├─────────────────────────┼──────────────────────────┤
│ Sensor Server (0x1100)  │ Sensor Client (0x1102)   │ ✅ Match!
│ OnOff Server (0x1000)   │ OnOff Client (0x1001)    │ ✅ Match!
│ Sensor Server (0x1100)  │ OnOff Client (0x1001)    │ ❌ No match
│ OnOff Server (0x1000)   │ Sensor Client (0x1102)   │ ❌ No match
└─────────────────────────┴──────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    SUMMARY: MESSAGE ROUTING RULES                   │
└─────────────────────────────────────────────────────────────────────┘

For a node to RECEIVE and UNDERSTAND a published message, ALL must be true:

┌───┬─────────────────────────────────────────────────────────┐
│ ✅ │ 1. Address Filtering                                   │
│   │    Message dst matches: unicast, subscribed group, or  │
│   │    0xFFFF (all nodes)                                   │
├───┼─────────────────────────────────────────────────────────┤
│ ✅ │ 2. Network Key (NetKey)                                │
│   │    Node has NetKey to decrypt network layer             │
├───┼─────────────────────────────────────────────────────────┤
│ ✅ │ 3. Application Key (AppKey)                            │
│   │    Node has AppKey to decrypt access layer              │
├───┼─────────────────────────────────────────────────────────┤
│ ✅ │ 4. Matching Client Model                               │
│   │    Node has the CLIENT model to understand opcode       │
│   │    Example: Sensor Client to parse SENSOR_STATUS (0x52) │
└───┴─────────────────────────────────────────────────────────┘

If ANY is false → Message is IGNORED (not processed)

┌─────────────────────────────────────────────────────────────────────┐
│                    PRACTICAL EXAMPLES                               │
└─────────────────────────────────────────────────────────────────────┘

Example 1: Gateway Collecting Sensor Data (Current Setup)
──────────────────────────────────────────────────────────

Configuration:
  - IMU publishes to: 0x0001 (provisioner unicast)
  - Only provisioner receives sensor data
  - Provisioner forwards to MQTT/cloud

✅ Use Case: IoT gateway collecting data from many sensors


Example 2: Multiple Displays Showing Same Sensor
──────────────────────────────────────────────────

Configuration:
  - IMU publishes to: 0xC001 (group "All Displays")
  - Display #1 (0x0013) subscribes to 0xC001
  - Display #2 (0x0014) subscribes to 0xC001
  - Both displays show IMU data in real-time

✅ Use Case: Multiple monitors in a factory


Example 3: Sensor Mesh with Multiple IMUs
──────────────────────────────────────────

Configuration:
  - IMU #1 (0x0010) publishes to: 0xC002 (group "Motion Sensors")
  - IMU #2 (0x0011) publishes to: 0xC002
  - IMU #3 (0x0012) publishes to: 0xC002
  - Central hub subscribes to 0xC002
  - Hub receives data from ALL IMUs

✅ Use Case: Motion tracking with multiple sensors


Example 4: Bidirectional Communication
───────────────────────────────────────

Configuration:
  - Light (0x0015) has BOTH:
    • OnOff Server (receives commands)
    • OnOff Client (sends status)

  - Light publishes status to: 0x0001 (provisioner)
  - Provisioner sends commands to: 0x0015 (unicast)

✅ Use Case: Smart light that reports state changes

┌─────────────────────────────────────────────────────────────────────┐
│                    KEY TAKEAWAYS                                    │
└─────────────────────────────────────────────────────────────────────┘

1. 📍 publish_addr determines WHO receives messages
   → Set during MODEL_PUB_SET in provisioning

2. 🔑 Nodes need MATCHING CLIENT models to understand messages
   → Sensor Client for Sensor Server messages
   → OnOff Client for OnOff Server messages

3. 🔐 All nodes need NetKey + AppKey to decrypt
   → NetKey: Network-level (all devices in mesh)
   → AppKey: Application-level (per feature/app)

4. 📡 Group addresses enable one-to-many communication
   → Multiple nodes subscribe to same group
   → Publisher sends once, all subscribers receive

5. 🎯 Unicast addresses enable one-to-one communication
   → Direct communication with specific device
   → Most efficient for point-to-point

