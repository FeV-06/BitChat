package com.bitchat.transport

/**
 * STATUS: FROZEN
 * 
 * This file is immutable.
 * Modification is PROHIBITED unless:
 * 1. Android API deprecation breaks compilation.
 * 2. Critical Security Patch forces syntax change.
 * 
 * Feature additions, logic changes, or refactors are REJECTED.
 */

import android.app.Service
import android.content.Intent
import android.os.IBinder
import java.util.UUID

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.os.Build

/**
 * Host Service for the Transport Adapter.
 * MeshService is currently a background service for development.
 * Foreground promotion is a deployment concern, not a protocol concern.
 * Responsibilities:
 * 1. Hold reference to Adapter & Engine.
 * 2. Detect OS Lifecycle events (Backgrounding).
 * 3. Report Constraints cleanly.
 */
class MeshService : Service() {

    private lateinit var adapter: BleTransportAdapter
    private lateinit var engine: ProtocolEngine 

    companion object {
        // Constants defined outside Adapter logic
        val SERVICE_UUID: UUID = UUID.fromString("00000000-0000-0000-0000-000000000000") // Replace with actual
        val RX_CHAR_UUID: UUID = UUID.fromString("00000000-0000-0000-0000-000000000001") // Replace with actual
        val TX_CHAR_UUID: UUID = UUID.fromString("00000000-0000-0000-0000-000000000002") // Replace with actual
    }

    override fun onCreate() {
        super.onCreate()
        
        // Android 8+ Requirement: Notification Channel
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel("mesh_svc", "Mesh Service", NotificationManager.IMPORTANCE_LOW)
            val manager = getSystemService(NotificationManager::class.java)
            manager.createNotificationChannel(channel)
        }
        
        // NOTE: Stub engine for wiring validation only.
        // Replace with real ProtocolEngine before production.
        engine = object : ProtocolEngine {
            override fun onPeerDiscovered(rssi: Int, advBytes: ByteArray) { println("Engine: Peer Discovered") }
            override fun onConnectionState(peerId: String, state: ConnectionState) { println("Engine: Conn State $state") }
            override fun onPacketReceived(peerId: String, data: ByteArray) { println("Engine: Packet Rx") }
            override fun onWriteResult(token: String, success: Boolean, error: String?) { println("Engine: Write Result $success") }
            override fun onSystemConstraint(type: ConstraintType, status: ConstraintStatus) { println("Engine: Constraint $type $status") }
        }

        // Pass UUIDs explicitly
        adapter = BleTransportAdapter(this, engine, SERVICE_UUID, RX_CHAR_UUID, TX_CHAR_UUID)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        // Foreground Promotion (Android 8+)
        // Foreground service is used strictly for OS compliance.
        // It does not imply connectivity, delivery, or reliability.
        // Honest Text: "Availability depends on Bluetooth and system state"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val notification = Notification.Builder(this, "mesh_svc")
                .setContentTitle("Mesh Active")
                .setContentText("Availability depends on Bluetooth and system state")
                .setSmallIcon(android.R.drawable.stat_notify_sync)
                .build()
            startForeground(1, notification)
        }
        
        adapter.reportBackground(false) // Report Foreground Re-entry
        // Service is not sticky by design. Protocol tolerates process death.
        return START_NOT_STICKY 
    }

    override fun onBind(intent: Intent?): IBinder? {
        return null 
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level == TRIM_MEMORY_UI_HIDDEN) {
            adapter.reportBackground(true)
        }
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        super.onTaskRemoved(rootIntent)
        adapter.reportBackground(true)
    }
    
    override fun onDestroy() {
        super.onDestroy()
        adapter.reportBackground(true)
    }
}
