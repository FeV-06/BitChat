from protocol_engine import ProtocolEngine
import time

def test_basic_exchange():
    print("--- Test 1: Basic Exchange ---")
    alice = ProtocolEngine()
    bob = ProtocolEngine()

    # Alice creates a message for Bob (target_id=b'BOB_ID__')
    # Note: In real system, TargetID is hash.
    pkt = alice.create_message(target_id=b'BOB_ID__', payload_content=b'Hello Bob')
    alice.receive_packet(pkt) # Alice stores it locally first
    
    print(f"Alice has {len(alice.store.get_all_ids())} messages.")
    print(f"Bob has {len(bob.store.get_all_ids())} messages.")
    
    # Sync
    alice.sync_with_peer(bob)
    
    print(f"Alice has {len(alice.store.get_all_ids())} messages.")
    print(f"Bob has {len(bob.store.get_all_ids())} messages.")
    
    assert len(bob.store.get_all_ids()) == 1
    stored_pkt = bob.store.get(pkt.message_id)
    assert stored_pkt is not None
    assert stored_pkt.payload == b'Hello Bob'
    assert stored_pkt.ttl == 254 # Decremented from 255
    print("PASS: Basic Exchange")

def test_ttl_expiry():
    print("\n--- Test 2: TTL Expiry ---")
    charlie = ProtocolEngine()
    dave = ProtocolEngine()
    
    # Packet with TTL=1
    pkt = charlie.create_message(target_id=b'DAVE_ID_', payload_content=b'Die Soon')
    pkt.ttl = 1
    charlie.receive_packet(pkt)
    
    charlie.sync_with_peer(dave)
    
    # Dave should NOT have it because 1 -> 0 drops it
    print(f"Charlie has {len(charlie.store.get_all_ids())} messages.")
    print(f"Dave has {len(dave.store.get_all_ids())} messages.")
    
    assert len(dave.store.get_all_ids()) == 0
    print("PASS: TTL Expiry")

def test_eviction_mode_a():
    print("\n--- Test 3: Mode A Eviction (Oldest First) ---")
    # Tiny capacity: enough for 2 messages
    # Header=22 bytes. Payload=10 bytes. Total ~32 bytes.
    # Capacity = 70 bytes.
    eve = ProtocolEngine(capacity=80) 
    
    pkt1 = eve.create_message(b'TGT1____', b'Msg 1')
    eve.receive_packet(pkt1)
    time.sleep(0.01)
    
    pkt2 = eve.create_message(b'TGT2____', b'Msg 2')
    eve.receive_packet(pkt2)
    time.sleep(0.01)
    
    print(f"Eve has {len(eve.store.get_all_ids())} messages (Full).")
    
    pkt3 = eve.create_message(b'TGT3____', b'Msg 3')
    eve.receive_packet(pkt3)
    
    print(f"Eve has {len(eve.store.get_all_ids())} messages (Evicted 1).")
    
    # Should have evicated pkt1 (Oldest/First)
    assert not eve.store.has(pkt1.message_id)
    assert eve.store.has(pkt2.message_id)
    assert eve.store.has(pkt3.message_id)
    print("PASS: Mode A Eviction")

if __name__ == "__main__":
    test_basic_exchange()
    test_ttl_expiry()
    test_eviction_mode_a()
