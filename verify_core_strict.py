import unittest
import struct
from ble_mesh_core import Packet, HEADER_FORMAT, HEADER_SIZE, PAYLOAD_MAX_SIZE

class TestCoreStrictness(unittest.TestCase):
    
    def test_strict_deserialization_success(self):
        # Valid Packet
        target = b"12345678"
        iv = b"I"*12
        payload = b"Hello"
        header = struct.pack(HEADER_FORMAT, 1, 10, 0, target, iv)
        data = header + payload
        
        pkt = Packet.deserialize(data)
        self.assertEqual(pkt.target_id, target)
        self.assertEqual(pkt.payload, payload)

    def test_truncate_rejection(self):
        # Header too short
        data = b"\x01\x0A" 
        with self.assertRaises(ValueError) as cm:
            Packet.deserialize(data)
        self.assertIn("short", str(cm.exception))

    def test_strict_header_invariants(self):
        # Test constructor invariants
        with self.assertRaises(ValueError):
            Packet(1, 10, 0, b"SHORT", b"I"*12, b"Pay")
        
        with self.assertRaises(ValueError):
            Packet(1, 10, 0, b"LONGTARGETID", b"I"*12, b"Pay")

        with self.assertRaises(ValueError):
            Packet(1, 10, 0, b"12345678", b"SHORTIV", b"Pay")

    def test_payload_limit(self):
        # Too big payload
        huge_payload = b"X" * (PAYLOAD_MAX_SIZE + 1)
        with self.assertRaises(ValueError):
            Packet(1, 10, 0, b"12345678", b"I"*12, huge_payload)

    def test_trailing_garbage_handling(self):
        # NOTE: Current implementation might accept extra bytes as part of payload if within MAX_SIZE?
        # Specification says: "strict serialization". 
        # If payload length is not encoded in header (it isn't), then Packet takes everything after header as payload.
        # So "Garbage" is just "More Payload" unless it exceeds MAX_PACKET_SIZE.
        # However, check if deserializer enforces MAX_PACKET_SIZE limit check.
        
        # Construct packet that exceeds MAX total size
        # Header (22) + Payload (490) = 512.
        # If we feed 513 bytes...
        
        target = b"12345678"
        iv = b"I"*12
        payload = b"X" * PAYLOAD_MAX_SIZE
        header = struct.pack(HEADER_FORMAT, 1, 10, 0, target, iv)
        data = header + payload + b"GARBAGE" # Exceeds limit
        
        # Deserializer calls constructor. Constructor checks payload size?
        # Constructor: if len(payload) > PAYLOAD_MAX_SIZE: raise ValueError
        # So this should raise ValueError.
        
        with self.assertRaises(ValueError):
            Packet.deserialize(data)

if __name__ == '__main__':
    unittest.main()
