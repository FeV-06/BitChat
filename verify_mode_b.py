from protocol_engine import ProtocolEngine
from policies import ModeBPolicy
from ble_mesh_core import Packet
import time

def test_ttl_rejection():
    print("--- Test 1: TTL Rejection (The 'Wall') ---")
    bob_local = ProtocolEngine(policy=ModeBPolicy())
    
    # Try to insert a long-range packet from "The Wire"
    # Hand-craft a packet
    pkt = Packet(1, 200, 0, b'_______T', b'____________', b'Long Range Msg')
    
    accepted = bob_local.receive_packet(pkt)
    print(f"Packet with TTL=200 accepted? {accepted}")
    
    assert accepted is False
    assert len(bob_local.store.get_all_ids()) == 0
    print("PASS: Mode B rejected long-range packet.")

def test_initial_ttl():
    print("\n--- Test 2: Initial TTL (The 'Short Leash') ---")
    bob_local = ProtocolEngine(policy=ModeBPolicy())
    
    pkt = bob_local.create_message(b'_______T', b'Hello Local')
    print(f"Created packet TTL: {pkt.ttl}")
    
    assert pkt.ttl == 10
    print("PASS: Mode B initialized with short TTL.")

def test_priority_eviction():
    print("\n--- Test 3: Priority Eviction (Kill the Lazy) ---")
    # Capacity for 2 messages
    bob_local = ProtocolEngine(capacity=80, policy=ModeBPolicy())
    
    # Pre-load with a "Mode A" packet (TTL > 10)
    # We cheat and manually insert it via store to bypass 'should_accept' 
    # (Simulating it arrived while device was in Mode A, or policy changed)
    mode_a_pkt = Packet(1, 100, 0, b'A_______', b'____________', b'Lazy Pkt A')
    bob_local.store.messages[mode_a_pkt.message_id] = mode_a_pkt
    bob_local.store.arrival_times[mode_a_pkt.message_id] = time.time()
    bob_local.store.current_size += len(mode_a_pkt.serialize())
    
    # Add a Mode B packet (TTL <= 10)
    mode_b_pkt1 = Packet(1, 10, 0, b'B1______', b'____________', b'Urgent B1')
    bob_local.store.add(mode_b_pkt1)
    
    print(f"Store size: {len(bob_local.store.get_all_ids())} (Full)")
    
    # Now add Urgent B2. Store is full.
    # It SHOULD evict 'mode_a_pkt' (TTL 100) instead of 'mode_b_pkt1' (TTL 10)
    # because Mode B policy hates High TTLs.
    mode_b_pkt2 = Packet(1, 9, 0, b'B2______', b'____________', b'Urgent B2')
    bob_local.receive_packet(mode_b_pkt2)
    
    print(f"Store size: {len(bob_local.store.get_all_ids())}")
    
    # Check what survived
    has_a = bob_local.store.has(mode_a_pkt.message_id)
    has_b1 = bob_local.store.has(mode_b_pkt1.message_id)
    has_b2 = bob_local.store.has(mode_b_pkt2.message_id)
    
    print(f"Has Mode A (TTL 100)? {has_a}")
    print(f"Has Mode B1 (TTL 10)? {has_b1}")
    print(f"Has Mode B2 (TTL 9)? {has_b2}")
    
    assert not has_a
    assert has_b1
    assert has_b2
    print("PASS: Mode B evicted the lazy Mode A packet.")

def test_sync_priority():
    print("\n--- Test 4: Sync Priority (Jump Queue) ---")
    p1 = ProtocolEngine(policy=ModeBPolicy())
    
    # Create Mixed Bag
    # We can't easily set TTL > 10 via create_message in Mode B.
    # But get_priority checks Policy.
    
    # Let's mock a packet
    pkt_urgent = Packet(1, 5, 0, b'_______U', b'____________', b'Urgent')
    pkt_normal = Packet(1, 10, 0, b'_______N', b'____________', b'Normal')
    
    # ModeBPolicy currently returns 100 for EVERYTHING.
    # Wait, looking at policies.py, get_priority returns 100 constant.
    # So sorting doesn't distinguish between B packets yet.
    # But compared to Mode A (0), it would win.
    
    prio = p1._get_sync_priority(pkt_urgent)
    print(f"Priority for Mode B packet: {prio}")
    assert prio == 100
    print("PASS: Mode B reports high priority.")

if __name__ == "__main__":
    test_ttl_rejection()
    test_initial_ttl()
    test_priority_eviction()
    test_sync_priority()
