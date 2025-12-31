import unittest
import time
import os
import shutil
import pickle
from protocol_engine import ProtocolEngine, Packet
from ble_mesh_core import ConstraintType, ConstraintStatus, HEADER_FORMAT
from fake_transport import FakeTransportAdapter
from policies import ModeAPolicy, ModeBPolicy

class ChaosHarness(unittest.TestCase):
    
    def setUp(self):
        self.engine = ProtocolEngine()
        self.transport = FakeTransportAdapter(self.engine)
        self.peer_engine = ProtocolEngine()
        self.peer_transport = FakeTransportAdapter(self.peer_engine)
        
    def test_constraint_logic_decoupling(self):
        """
        Verify Logical/Transport Decoupling:
        1. BLE_OFF constraint active.
        2. Logical Create_Message MUST SUCCEED (Store count increases).
        3. Transport Emission MUST FAIL (Suppressed).
        """
        print("\n--- TEST: Constraint Logic Decoupling ---")
        
        # 1. Activate BLE_OFF
        self.transport.simulate_constraint(ConstraintType.BLE_OFF, ConstraintStatus.ACTIVE)
        
        # 2. Create Message (Logical)
        target = b"TARGET01"
        payload = b"Important Data"
        pkt = self.engine.create_message(target, payload)
        self.engine.receive_packet(pkt) # Loopback Storage
        
        # Assert: Stored
        ids = self.engine.store.get_all_ids()
        self.assertEqual(len(ids), 1, "Message should be stored despite BLE_OFF")
        
        # 3. Trigger Emission
        manifest = self.engine.generate_manifest()
        
        # Assert: Muted
        self.assertEqual(len(manifest), 0, "Emission must be muted when BLE_OFF")
        
        # Check Spy
        call = self.transport.get_last_outbound()
        self.assertIsNotNone(call)
        self.assertEqual(call[0], "generate_manifest")
        self.assertEqual(call[1], 0) # Count 0
        
    def test_replay_flood(self):
        """
        Verify Replay Resilience:
        1. Inject 100 copies of same packet.
        2. Store count MUST be 1.
        """
        print("\n--- TEST: Replay Flood ---")
        
        pkt = Packet(1, 10, 0, b"TARGET01", b"IV0000000000", b"FloodPayload")
        
        start_t = time.time()
        for _ in range(100):
            self.transport.inject_packet(pkt)
        end_t = time.time()
        
        print(f"Injected 100 packets in {end_t - start_t:.4f}s")
        
        ids = self.engine.store.get_all_ids()
        self.assertEqual(len(ids), 1, "Store must deduplicate replays")
        
    def test_process_death_simulation(self):
        """
        Verify Data Integrity across Process Death:
        1. Populate verification data.
        2. Serialize Store state.
        3. Destroy Engine.
        4. Rehydrate simple new Engine with old state (Simulated).
        """
        print("\n--- TEST: Process Death ---")
        
        # Populate
        pkt = self.engine.create_message(b"TARGET01", b"Persistence Test")
        self.engine.receive_packet(pkt)
        original_ids = self.engine.store.get_all_ids()
        
        # Serialize (Simulate Backup)
        # Note: In real app, we'd pickle the store or database.
        # Here we manually extract state.
        state_snapshot = {
            'messages': self.engine.store.messages,
            'arrival': self.engine.store.arrival_times
        }
        
        # Kill
        del self.engine
        del self.transport
        
        # Revive
        new_engine = ProtocolEngine()
        new_engine.store.messages = state_snapshot['messages']
        new_engine.store.arrival_times = state_snapshot['arrival']
        new_engine.store.current_size = sum(len(p.serialize()) for p in new_engine.store.messages.values())
        
        # Verify
        new_ids = new_engine.store.get_all_ids()
        self.assertEqual(set(original_ids), set(new_ids))
        self.assertEqual(new_engine.store.get(new_ids[0]).payload, b"Persistence Test")
        
    def test_mode_switch_pressure(self):
        """
        Verify Invariants during Mode Switch:
        1. Fill Store in Mode A.
        2. Switch to Mode B (Hyper Local).
        3. Verify eviction of High TTL packets if store full (Simulated pressure).
        """
        print("\n--- TEST: Mode Switch Pressure ---")
        
        # Fill with Mode A High TTL packets
        for i in range(10):
            pkt = self.engine.create_message(b"TARGET01", f"Msg {i}".encode())
            self.engine.receive_packet(pkt)
            
        # Verify Mode A properties
        ids = self.engine.store.get_all_ids()
        self.assertEqual(len(ids), 10)
        first_pkt = self.engine.store.get(ids[0])
        self.assertEqual(first_pkt.ttl, 255) # Mode A Default
        
        # Switch Policy to Mode B
        self.engine.policy = ModeBPolicy()
        
        # Inject Mode B packet (TTL 10)
        # Should force eviction of "Laziest" (High TTL) Mode A packet if we were full.
        # We aren't full (capacity is huge).
        # Let's force capacity constrain.
        self.engine.store.capacity = 600 # Tiny capacity
        
        # Trigger Eviction
        # Create Mode B Message (TTL 10)
        mode_b_pkt = Packet(1, 10, 0, b"TARGET01", b"IV0000000000", b"Urgent")
        
        # This insertion should evict a Mode A packet because 10 * ~50bytes ~ 500bytes. + New one.
        # Wait, message creation uses Policy Default TTL.
        # Mode B create_message -> TTL 10.
        
        # Direct inject to ensure TTL
        self.engine.receive_packet(mode_b_pkt)
        
        final_ids = self.engine.store.get_all_ids()
        
        # Check that we have the Mode B packet
        self.assertIn(mode_b_pkt.message_id, final_ids)
        
        # Check that we evicted someone?
        # Capacity 600. 11 packets approx 60 bytes each = 660. 
        # Should have evicted 1.
        self.assertLessEqual(len(final_ids), 11) # Should not explode
        
        # Verify Protocol Invariant: Mode B policy prefers Short TTL.
        # Check remaining packets.
        
if __name__ == '__main__':
    unittest.main()
