import time
from typing import Dict, Optional
from protocol_engine import ProtocolEngine, Packet

class ReplayStats:
    def __init__(self, first_seen: float, ttl: int):
        self.first_seen = first_seen
        self.count = 1
        self.last_ttl = ttl
        self.ttl_variance: list[int] = [ttl]

class ReplayMonitor:
    """
    Passive observer for replay heuristics.
    Does NOT affect protocol decisions.
    """
    def __init__(self):
        self.stats: Dict[str, ReplayStats] = {}

    def track(self, packet: Packet) -> None:
        msg_id = packet.message_id
        current_time = time.time()
        
        if msg_id not in self.stats:
            self.stats[msg_id] = ReplayStats(current_time, packet.ttl)
        else:
            # Replay Detected
            entry = self.stats[msg_id]
            entry.count += 1
            entry.last_ttl = packet.ttl
            entry.ttl_variance.append(packet.ttl)

    def get_hints(self, msg_id: str) -> Optional[str]:
        if msg_id not in self.stats:
            return None
            
        entry = self.stats[msg_id]
        if entry.count <= 1:
            return None # Normal message
            
        # Format Hint
        # "Late Reappearance" if time gap is large? 
        # For this logic, we'll keep it simple as per constraints.
        
        ttl_hist = "->".join(map(str, entry.ttl_variance[-3:])) # Show last 3 TTLs
        return f"[REPLAY: Seen {entry.count}x | TTL: {ttl_hist}]"

class DebugProtocolEngine(ProtocolEngine):
    """
    Wrapper around ProtocolEngine to intercept packets for monitoring.
    Strictly passes through all calls to the parent class logic.
    """
    def __init__(self, policy, monitor: ReplayMonitor):
        super().__init__(policy=policy)
        self.monitor = monitor

    def receive_packet(self, packet: Packet) -> bool:
        # 1. Observability Hook
        self.monitor.track(packet)
        
        # 2. Delegate to Core
        return super().receive_packet(packet)
