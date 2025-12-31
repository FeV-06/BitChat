from typing import List
from ble_mesh_core import StoragePolicy, Packet

class ModeAPolicy(StoragePolicy):
    """
    Mode A: 'Deep Reach' / Piggyback Policy
    - Accept everything valid.
    - Evict oldest first (FIFO-like) when full.
    - Prioritize reach over latency.
    """

    def should_accept(self, packet: Packet) -> bool:
        # Constraint: Strict TTL Monotonicity
        if packet.ttl <= 0:
            return False
        return True

    def get_eviction_candidates(self, stored_packets: List[Packet], incoming_packet: Packet) -> List[str]:
        # Simple Strategy: Evict Oldest First.
        if not stored_packets:
            return []
        
        # Assumption: stored_packets is in insertion order (Oldest first)
        victim = stored_packets[0]
        return [victim.message_id]

    # Extension Points
    def get_scan_duty_cycle(self) -> float:
        """Returns % active time. Mode A is lazy (e.g. 5%)."""
        return 0.05

    def get_initial_ttl(self) -> int:
        """Mode A messages live long."""
        return 255
        
    def get_priority(self, packet: Packet) -> int:
        """Mode A has standard priority."""
        return 0


class ModeBPolicy(StoragePolicy):
    """
    Mode B: 'Hyper Local' / Immediacy Policy
    - Reject packets with TTL > 10 (Enforce local only).
    - Evict High-TTL (Reach) packets first to make room.
    - High priority during sync.
    """

    def should_accept(self, packet: Packet) -> bool:
        if packet.ttl <= 0:
            return False
        # Constraint: Hyper Local only
        if packet.ttl > 10:
            return False
        return True

    def get_eviction_candidates(self, stored_packets: List[Packet], incoming_packet: Packet) -> List[str]:
        # Logic: "Kill the Lazy" (Evict Mode A packets first)
        
        # Identify packets that look like "Mode A" (TTL > 10)
        reach_packets = [p for p in stored_packets if p.ttl > 10]
        
        candidates = []
        if reach_packets:
            # Evict the one with highest TTL (The most "Reach-like")
            # Or just the oldest Reach packet.
            # Let's hit the Highest TTL to be aggressive against long-range stuff.
            reach_packets.sort(key=lambda p: p.ttl, reverse=True)
            candidates.append(reach_packets[0].message_id)
        else:
            # If only Mode B packets exist, evict oldest Mode B (FIFO)
            if stored_packets:
                candidates.append(stored_packets[0].message_id)
                
        return candidates

    def get_scan_duty_cycle(self) -> float:
        return 0.50 # High duty cycle

    def get_initial_ttl(self) -> int:
        return 10 # Short range
        
    def get_priority(self, packet: Packet) -> int:
        return 100 # High priority
