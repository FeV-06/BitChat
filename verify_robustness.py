from protocol_engine import ProtocolEngine
from ble_mesh_core import Packet
import time

def test_duplicate_delivery():
    print("--- Test 1: Duplicate Delivery Protection ---")
    alice = ProtocolEngine()
    
    pkt = Packet(1, 20, 0, b'_______T', b'____________', b'Repeat Me')
    
    # First delivery
    accepted1 = alice.receive_packet(pkt)
    print(f"Delivery 1 accepted? {accepted1}")
    assert accepted1 is True
    
    # Second delivery (Duplicate)
    accepted2 = alice.receive_packet(pkt)
    print(f"Delivery 2 accepted? {accepted2}")
    assert accepted2 is True # It returns True because "I have it". 
    # Wait, check implementation: 
    # stored = self.store.add(packet)
    # Store.add returns True if exists.
    # So both return True.
    # We must verify the store count didn't increase.
    
    assert len(alice.store.get_all_ids()) == 1
    print("PASS: Store count remained 1.")

def test_drop_mid_transfer():
    print("\n--- Test 2: Connection Drop Mid-Transfer ---")
    sender = ProtocolEngine()
    receiver = ProtocolEngine()
    
    # Setup Sender with 10 messages
    for i in range(10):
        sender.create_message(b'_______T', f'Msg {i}'.encode())
        if i >= 0: # Ensure they are stored
            # create_message doesn't auto-store in current impl? 
            # Check ProtocolEngine.create_message()... returns Packet. 
            # It DOES NOT store it. User must store it.
            # Fix: sender.receive_packet(pkt)
            pass

    # Create and store 10 msgs
    msgs = []
    for i in range(10):
        pkt = sender.create_message(b'_______T', f'Msg {i}'.encode())
        sender.receive_packet(pkt)
        msgs.append(pkt)

    print(f"Sender has {len(sender.store.get_all_ids())} messages.")
    
    # Receiver Empty
    # 1. Exchange Manifests
    receiver_manifest = receiver.generate_manifest()
    
    # 2. Sender calculates Delta
    to_send = sender.process_peer_manifest(receiver_manifest)
    print(f"Sender queue size: {len(to_send)}")
    assert len(to_send) == 10
    
    # 3. Transfer ONLY 5 (Simulate Drop)
    for i in range(5):
        pkt = to_send[i]
        wire_pkt = Packet(pkt.version, pkt.ttl - 1, pkt.flags, pkt.target_id, pkt.iv, pkt.payload)
        receiver.receive_packet(wire_pkt)
        
    print(f"Connection Dropped.")
    
    # Verify Receiver State
    print(f"Receiver has {len(receiver.store.get_all_ids())} messages.")
    assert len(receiver.store.get_all_ids()) == 5
    
    # Verify System Integrity (Sender is fine, Receiver is fine)
    # The atomicity is per-packet. Partial state is valid state.
    print("PASS: Partial transfer resulted in stable partial state.")

def test_replay_manifest():
    print("\n--- Test 3: Replayed Manifest (Stale View) ---")
    sender = ProtocolEngine()
    receiver = ProtocolEngine()
    
    # Sender has Msg A
    pktA = sender.create_message(b'_______T', b'Msg A')
    sender.receive_packet(pktA)
    
    # 1. Receiver generates Manifest (Empty)
    captured_manifest_t0 = receiver.generate_manifest()
    
    # 2. Sync happens, Receiver gets Msg A
    to_send = sender.process_peer_manifest(captured_manifest_t0)
    for pkt in to_send:
        receiver.receive_packet(pkt)
        
    assert len(receiver.store.get_all_ids()) == 1
    print("Receiver has Msg A.")
    
    # 3. ATTACK: Malicious actor (or bug) replays old Empty Manifest
    # despite Receiver actually having Msg A now.
    print("Replaying old empty manifest...")
    
    to_send_again = sender.process_peer_manifest(captured_manifest_t0)
    
    # Sender SHOULD think Receiver needs Msg A again
    print(f"Sender output size: {len(to_send_again)}")
    assert len(to_send_again) == 1
    
    # 4. Sender pushes Msg A again
    pkt_resent = to_send_again[0]
    accepted = receiver.receive_packet(pkt_resent)
    
    # Receiver should accept it (idempotent) but count remains 1
    assert len(receiver.store.get_all_ids()) == 1
    print("PASS: Replayed manifest caused re-transmission but no data corruption.")

def test_out_of_order_handshake():
    print("\n--- Test 4: Out of Order (Statelessness) ---")
    # Sending a packet WITHOUT a manifest exchange
    node = ProtocolEngine()
    pkt = Packet(1, 10, 0, b'_______T', b'____________', b'Surprise!')
    
    # Just shove it in
    node.receive_packet(pkt)
    
    assert len(node.store.get_all_ids()) == 1
    print("PASS: Protocol accepts unsolicited messages (Push Model).")

if __name__ == "__main__":
    test_duplicate_delivery()
    test_drop_mid_transfer()
    test_replay_manifest()
    test_out_of_order_handshake()
