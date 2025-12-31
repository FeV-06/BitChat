import hashlib
import struct
import time
from typing import List, Optional, Dict, Tuple
from abc import ABC, abstractmethod
from enum import Enum, auto

class ConstraintType(Enum):
    BLE_OFF = auto()
    LOCATION_OFF = auto()
    HIGH_LATENCY = auto() # Doze
    SYSTEM_LIMITATION = auto()
    PERMISSION_DENIED = auto()

class ConstraintStatus(Enum):
    ACTIVE = auto()
    INACTIVE = auto()

# --- Core Constants ---
MAX_PACKET_SIZE = 512
HEADER_FORMAT = "!BBB8s12s"  # Version(1), TTL(1), Flags(1), TargetID(8), IV(12)
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)
PAYLOAD_MAX_SIZE = MAX_PACKET_SIZE - HEADER_SIZE

class Packet:
    def __init__(self, version: int, ttl: int, flags: int, target_id: bytes, iv: bytes, payload: bytes):
        self.version = version
        self.ttl = ttl
        self.flags = flags
        self.target_id = target_id
        self.iv = iv
        self.payload = payload
        
        # Invariants Check
        if len(self.target_id) != 8:
            raise ValueError("TargetID must be 8 bytes")
        if len(self.iv) != 12:
            raise ValueError("IV must be 12 bytes")
        if len(self.payload) > PAYLOAD_MAX_SIZE:
            raise ValueError(f"Payload exceeds max size {PAYLOAD_MAX_SIZE}")

    @property
    def message_id(self) -> str:
        """Content-Addressable ID: SHA256(Header + Payload)"""
        header = struct.pack(HEADER_FORMAT, self.version, self.ttl, self.flags, self.target_id, self.iv)
        # Note: We hash the FULL content including mutable TTL? 
        # Design decision: If TTL changes, ID changes? 
        # Ideally, Message ID should be immutable across hops for deduplication.
        # FIX: Hash the immutable parts only (Payload + Target + IV + OriginSig if present).
        # For this minimal core, we hash TargetID + IV + Payload.
        hasher = hashlib.sha256()
        hasher.update(self.target_id)
        hasher.update(self.iv)
        hasher.update(self.payload)
        return hasher.hexdigest()

    def serialize(self) -> bytes:
        header = struct.pack(HEADER_FORMAT, self.version, self.ttl, self.flags, self.target_id, self.iv)
        return header + self.payload

    @classmethod
    def deserialize(cls, data: bytes) -> 'Packet':
        if len(data) < HEADER_SIZE:
            raise ValueError("Data too short")
        header_data = data[:HEADER_SIZE]
        version, ttl, flags, target_id, iv = struct.unpack(HEADER_FORMAT, header_data)
        payload = data[HEADER_SIZE:]
        return cls(version, ttl, flags, target_id, iv, payload)

class StoragePolicy(ABC):
    """Extension Point: Policy decides what to keep and what to drop."""
    @abstractmethod
    def should_accept(self, packet: Packet) -> bool:
        pass

    @abstractmethod
    def get_eviction_candidates(self, stored_packets: List[Packet], incoming_packet: Packet) -> List[str]:
        """Returns list of Message IDs to evict to make room."""
        pass

class MessageStore:
    def __init__(self, capacity_bytes: int, policy: StoragePolicy):
        self.capacity = capacity_bytes
        self.current_size = 0
        self.messages: Dict[str, Packet] = {}
        self.arrival_times: Dict[str, float] = {}
        self.policy = policy

    def has(self, msg_id: str) -> bool:
        return msg_id in self.messages

    def get(self, msg_id: str) -> Optional[Packet]:
        return self.messages.get(msg_id)

    def add(self, packet: Packet) -> bool:
        msg_id = packet.message_id
        if msg_id in self.messages:
            return True # Already have it

        # 1. Policy Check: Do we even want this?
        if not self.policy.should_accept(packet):
            return False

        # 2. Capacity Check
        packet_size = len(packet.serialize())
        while self.current_size + packet_size > self.capacity:
            # We need to make room. Ask policy what to kill.
            stored_list = list(self.messages.values())
            candidates = self.policy.get_eviction_candidates(stored_list, packet)
            
            if not candidates:
                # Policy refuses to evict anything to make room for this.
                return False
            
            # Evict first candidate
            victim_id = candidates[0]
            if victim_id in self.messages:
                victim_size = len(self.messages[victim_id].serialize())
                del self.messages[victim_id]
                del self.arrival_times[victim_id]
                self.current_size -= victim_size

        # 3. Store
        self.messages[msg_id] = packet
        self.arrival_times[msg_id] = time.time()
        self.current_size += packet_size
        return True

    def get_all_ids(self) -> List[str]:
        return list(self.messages.keys())
