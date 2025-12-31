import time
import sys
from replay_observer import ReplayMonitor, DebugProtocolEngine
from policies import ModeAPolicy
from protocol_engine import Packet

def test_replay_tracking():
    print("--- Test 1: Replay Tracking ---")
    monitor = ReplayMonitor()
    engine = DebugProtocolEngine(ModeAPolicy(), monitor)
    
    # Send Msg 1
    target = b"TARGET__"
    pkt = engine.create_message(target, b"Hello")
    engine.receive_packet(pkt)
    
    # Check Mon
    stats = monitor.stats[pkt.message_id]
    assert stats.count == 1
    print("Initial Count: 1 (PASS)")
    
    # Replay
    engine.receive_packet(pkt)
    stats = monitor.stats[pkt.message_id]
    assert stats.count == 2
    print("Replay Count: 2 (PASS)")
    
    # Hint Generation
    hint = monitor.get_hints(pkt.message_id)
    print(f"Hint: {hint}")
    assert "REPLAY" in hint
    assert "Seen 2x" in hint
    print("Hint Formatting (PASS)")

def test_late_reappearance_heuristic():
    print("\n--- Test 2: Late Reappearance (TTL variation) ---")
    monitor = ReplayMonitor()
    engine = DebugProtocolEngine(ModeAPolicy(), monitor)
    
    # First arrival (TTL=255)
    pkt = engine.create_message(b"TARGET__", b"VarianceCheck")
    pkt.ttl = 255
    engine.receive_packet(pkt)
    
    # Reappearance (TTL=250)
    pkt.ttl = 250
    engine.receive_packet(pkt)
    
    hint = monitor.get_hints(pkt.message_id)
    print(f"Variance Hint: {hint}")
    assert "255->250" in hint
    print("TTL Variance Tracked (PASS)")

def test_ui_integration():
    print("\n--- Test 3: UI Integration (Mocked) ---")
    # Simulate UI Logic
    debug_mode = False
    monitor = ReplayMonitor()
    
    # Add a replay
    msg_id = "test_id"
    stats = monitor.stats[msg_id] = type('obj', (object,), {'count': 2, 'ttl_variance': [10, 10]})()
    
    # Debug OFF
    hint_out = ""
    if debug_mode:
        hint_out = monitor.get_hints(msg_id) # Won't run
    assert hint_out == ""
    print("Debug OFF: No Hints (PASS)")
    
    # Debug ON
    debug_mode = True
    # We need to manually construct the object stats compatible with get_hints if we skip track()
    # Or just use the real monitor
    monitor = ReplayMonitor()
    pkt = Packet(1, 10, 0, b"12345678", b"1"*12, b"Payload")
    monitor.track(pkt)
    monitor.track(pkt)
    
    if debug_mode:
        hint_out = monitor.get_hints(pkt.message_id)
        
    assert "REPLAY" in hint_out
    print("Debug ON: Hints Visible (PASS)")

if __name__ == "__main__":
    test_replay_tracking()
    test_late_reappearance_heuristic()
    test_ui_integration()
