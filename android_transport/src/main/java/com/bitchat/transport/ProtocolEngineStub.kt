package com.bitchat.transport

// Enums defining state and constraints
enum class ConnectionState {
    CONNECTED,
    DISCONNECTED,
    CONNECTING_FAILED // Distinct from DISCONNECTED for early failures
}

enum class ConstraintType {
    BACKGROUND,
    BLE_OFF,
    LOCATION_OFF,
    HIGH_LATENCY, // Doze
    SYSTEM_LIMITATION, // Throttling, Hardware not supported
    PERMISSION_DENIED // Runtime Permission Revoked
}

enum class ConstraintStatus {
    ACTIVE,
    INACTIVE
}

/**
 * Interface for the Protocol Engine.
 * The Adapter calls these methods to report events.
 * The Implementation (Core) is responsible for all logic.
 */
interface ProtocolEngine {
    fun onPeerDiscovered(rssi: Int, advBytes: ByteArray)
    fun onConnectionState(peerId: String, state: ConnectionState)
    fun onPacketReceived(peerId: String, data: ByteArray)
    fun onWriteResult(token: String, success: Boolean, error: String?)
    fun onSystemConstraint(type: ConstraintType, status: ConstraintStatus)
}
