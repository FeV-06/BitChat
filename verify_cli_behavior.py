import sys
import unittest
from unittest.mock import MagicMock

# Mock termios/tty BEFORE importing cli_simulation
sys.modules['termios'] = MagicMock()
sys.modules['tty'] = MagicMock()

from cli_simulation import get_ui_view, sim
from replay_observer import ReplayMonitor

def test_contract_vocab():
    print("--- Test 1: Vocabulary Constraints ---")
    
    sim.mode = "B"
    sim.peers_nearby = True
    sim.simulated_time = 1000.0
    
    msg_id = "test_msg"
    sim.message_status[msg_id] = {
        "protocol_state": "Beaming", 
        "timestamp": 1000.0
    }
    
    class MockPacket:
         def __init__(self, ttl): self.ttl = ttl; self.payload=b"M"

    view = get_ui_view(msg_id, MockPacket(10))
    print(f"View Output: {view}")
    
    if "Beaming" in view or "Sending" in view:
        print("FAIL: Found effort-based verb in UI output.")
        sys.exit(1)
        
    if "VALIDITY" not in view:
        print("FAIL: Mode B countdown did not use 'VALIDITY' term.")
        sys.exit(1)
        
    print("PASS: Vocabulary constraints met.")

if __name__ == "__main__":
    test_contract_vocab()
