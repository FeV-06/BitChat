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

import android.bluetooth.*
import android.bluetooth.le.*
import android.content.Context
import android.os.Handler
import android.os.HandlerThread
import java.util.UUID
import java.util.concurrent.ConcurrentHashMap

/**
 * Mechanical Adapter between Android BLE and Protocol Engine.
 * Responsibilities:
 * 1. Raw IO (Write/Notify)
 * 2. Constraint Reporting
 * 3. Lifecycle Mapping
 * 
 * NON-GOALS:
 * - Retries (Engine job)
 * - Buffering (Engine job)
 * - Logic/Parsing (Engine job)
 */
class BleTransportAdapter(
    private val context: Context,
    private val engine: ProtocolEngine,
    private val serviceUuid: UUID,
    private val rxCharUuid: UUID,
    private val txCharUuid: UUID // For notifications (wired externally within Engine or Service listener)
) {
    private val bluetoothManager = context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
    private val adapter: BluetoothAdapter? = bluetoothManager.adapter
    private val scanner: BluetoothLeScanner? = adapter?.bluetoothLeScanner
    
    // Dedicated Protocol Thread
    private val protocolThread = HandlerThread("ProtocolThread").apply { start() }
    private val engineHandler = Handler(protocolThread.looper)

    private val activeGatts = ConcurrentHashMap<String, BluetoothGatt>()
    
    // Token Management: Characteristic Instance -> Token
    // We map the actual characteristic object used for the write 
    // to the token representing that operation.
    private val pendingWrites = ConcurrentHashMap<BluetoothGattCharacteristic, String>()

    // --- Downstream Commands (Engine -> Adapter) ---

    fun startScan(filters: List<ScanFilter>, settings: ScanSettings) {
        if (adapter == null || !adapter.isEnabled) {
            emitConstraint(ConstraintType.BLE_OFF, ConstraintStatus.ACTIVE)
            return
        }
        
        try {
            scanner?.startScan(filters, settings, scanCallback)
        } catch (e: SecurityException) {
             emitConstraint(ConstraintType.PERMISSION_DENIED, ConstraintStatus.ACTIVE) 
        }
    }

    fun stopScan() {
        if (adapter?.isEnabled == true) {
            try {
                scanner?.stopScan(scanCallback)
            } catch (e: SecurityException) { 
                emitConstraint(ConstraintType.PERMISSION_DENIED, ConstraintStatus.ACTIVE)
            }
        }
    }

    fun connect(peerId: String) {
        try {
            val device = adapter?.getRemoteDevice(peerId)
            device?.connectGatt(context, false, gattCallback, BluetoothDevice.TRANSPORT_LE)
        } catch (e: IllegalArgumentException) {
            emitConnectionState(peerId, ConnectionState.CONNECTING_FAILED)
        } catch (e: SecurityException) {
            emitConnectionState(peerId, ConnectionState.CONNECTING_FAILED)
        }
    }

    fun disconnect(peerId: String) {
        val gatt = activeGatts[peerId]
        if (gatt != null) {
            try {
                gatt.disconnect()
                gatt.close()
            } catch (e: SecurityException) { }
            activeGatts.remove(peerId)
            emitConnectionState(peerId, ConnectionState.DISCONNECTED)
        }
    }

    fun send(peerId: String, data: ByteArray): String {
        val token = UUID.randomUUID().toString()
        
        val gatt = activeGatts[peerId]
        if (gatt == null) {
            engineHandler.post { engine.onWriteResult(token, false, "Not Connected") }
            return token
        }
        
        val service = gatt.getService(serviceUuid)
        val char = service?.getCharacteristic(rxCharUuid)
        
        if (char != null) {
            // Clone or Use Instance logic: 
            // Since we can't reliably clone, we use the instance and acknowledge 
            // that concurrent writes to the SAME instance will overwrite the token mapping.
            // This is "Correct" for a dumb pipe -- last write initiates the physical state.
            
            char.value = data
            char.writeType = BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE
            
            pendingWrites[char] = token
            
            try {
                val success = gatt.writeCharacteristic(char)
                if (!success) {
                    pendingWrites.remove(char) 
                    engineHandler.post { engine.onWriteResult(token, false, "Local Write Failed") }
                }
            } catch (e: SecurityException) {
                pendingWrites.remove(char)
                engineHandler.post { engine.onWriteResult(token, false, "Permission Denied") }
            }
        } else {
            engineHandler.post { engine.onWriteResult(token, false, "Service Not Found") }
        }
        
        return token
    }

    // --- Upstream Events (Callbacks) ---

    private val scanCallback = object : ScanCallback() {
        override fun onScanResult(callbackType: Int, result: ScanResult?) {
            result?.let {
                val rssi = it.rssi
                val record = it.scanRecord
                val bytes = record?.bytes 
                
                if (bytes != null) {
                    engineHandler.post {
                         engine.onPeerDiscovered(rssi, bytes)
                    }
                }
            }
        }
        
        override fun onScanFailed(errorCode: Int) {
            engineHandler.post {
                engine.onSystemConstraint(ConstraintType.SYSTEM_LIMITATION, ConstraintStatus.ACTIVE)
            }
        }
    }

    private val gattCallback = object : BluetoothGattCallback() {
        override fun onConnectionStateChange(gatt: BluetoothGatt, status: Int, newState: Int) {
            val peerId = gatt.device.address
            
            engineHandler.post {
                if (status != BluetoothGatt.GATT_SUCCESS) {
                    activeGatts.remove(peerId)
                    gatt.close()
                    engine.onConnectionState(peerId, ConnectionState.CONNECTING_FAILED)
                    return@post
                }

                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    activeGatts[peerId] = gatt
                    try { gatt.discoverServices() } catch (e: SecurityException) {}
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    activeGatts.remove(peerId)
                    gatt.close()
                    engine.onConnectionState(peerId, ConnectionState.DISCONNECTED)
                }
            }
        }
        
        override fun onServicesDiscovered(gatt: BluetoothGatt, status: Int) {
            val peerId = gatt.device.address
            engineHandler.post {
                if (status == BluetoothGatt.GATT_SUCCESS) {
                     engine.onConnectionState(peerId, ConnectionState.CONNECTED)
                } else {
                     gatt.disconnect()
                }
            }
        }

        override fun onCharacteristicWrite(gatt: BluetoothGatt, characteristic: BluetoothGattCharacteristic, status: Int) {
             val success = (status == BluetoothGatt.GATT_SUCCESS)
             
             // Retrieve Token by Characteristic Instance
             val token = pendingWrites.remove(characteristic)
             
             if (token != null) {
                 engineHandler.post {
                     engine.onWriteResult(token, success, if(success) null else "GattStatus: $status")
                 }
             }
        }

        override fun onCharacteristicChanged(gatt: BluetoothGatt, characteristic: BluetoothGattCharacteristic) {
            val peerId = gatt.device.address
            val data = characteristic.value 
            
            engineHandler.post {
                engine.onPacketReceived(peerId, data)
            }
        }
    }
    
    // --- Lifecycle / Constraints ---
    
    fun reportBackground(isBackground: Boolean) {
        val status = if (isBackground) ConstraintStatus.ACTIVE else ConstraintStatus.INACTIVE
        engineHandler.post {
            engine.onSystemConstraint(ConstraintType.BACKGROUND, status)
        }
    }

    private fun emitConstraint(type: ConstraintType, status: ConstraintStatus) {
        engineHandler.post { engine.onSystemConstraint(type, status) }
    }
    
    private fun emitConnectionState(peerId: String, state: ConnectionState) {
        engineHandler.post { engine.onConnectionState(peerId, state) }
    }
}
