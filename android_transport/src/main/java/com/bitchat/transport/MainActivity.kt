package com.bitchat.transport

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Toast

class MainActivity : Activity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val permissions = arrayOf(
                Manifest.permission.BLUETOOTH_SCAN,
                Manifest.permission.BLUETOOTH_ADVERTISE,
                Manifest.permission.BLUETOOTH_CONNECT
            )
            
            val missing = permissions.filter { 
                checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED 
            }
            
            if (missing.isNotEmpty()) {
                requestPermissions(missing.toTypedArray(), 100)
            } else {
                startMeshService()
            }
        } else {
            // Legacy (<12) logic omitted for brevity as per instructions focusing on 12+
            startMeshService()
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 100) {
            val anyDenied = grantResults.any { it != PackageManager.PERMISSION_GRANTED }
            if (anyDenied) {
                // Honest UX: Constraint remains active.
                Toast.makeText(this, "Mesh Disabled - Permission Denied", Toast.LENGTH_LONG).show()
                // Start anyway so Service can report Constraint to Engine
                startMeshService()
            } else {
                startMeshService()
            }
        }
    }
    
    private fun startMeshService() {
        val intent = Intent(this, MeshService::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            startForegroundService(intent)
        } else {
            startService(intent)
        }
        finish() // Launcher UX: We don't need to stay open.
    }
}
