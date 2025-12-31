from typing import List, Set, Optional, Callable
from ble_mesh_core import MessageStore, Packet, MAX_PACKET_SIZE, StoragePolicy, ConstraintType, ConstraintStatus
from policies import ModeAPolicy

class ProtocolEngine:
    def __init__(self, capacity: int = 200 * 1024 * 1024, policy: Optional[StoragePolicy] = None): # 200MB
        self.policy = policy if policy else ModeAPolicy()
        self.store = MessageStore(capacity, self.policy)
        self.local_identity = b"MY_ID_00" # Dummy 8 bytes
        
        # System State
        self.constraints: dict = {}
        self.outbound_monitor: Optional[Callable[[str, int], None]] = None

    def set_outbound_monitor(self, callback: Callable[[str, int], None]):
        """Chaos Harness hook to spy on intent."""
        self.outbound_monitor = callback

    def on_system_constraint(self, c_type: ConstraintType, status: ConstraintStatus):
        self.constraints[c_type] = status
        
    def _is_transmission_allowed(self) -> bool:
        # Check Critical Constraints
        if self.constraints.get(ConstraintType.BLE_OFF) == ConstraintStatus.ACTIVE:
            return False
        if self.constraints.get(ConstraintType.PERMISSION_DENIED) == ConstraintStatus.ACTIVE:
            return False
        return True

    def create_message(self, target_id: bytes, payload_content: bytes) -> Packet:
        """User API to send a message."""
        # Create packet with default Policy TTL
        return Packet(
            version=1,
            ttl=self.policy.get_initial_ttl(),
            flags=0x00,
            target_id=target_id,
            iv=b"0"*12, # Dummy IV
            payload=payload_content
        )

    def receive_packet(self, packet: Packet) -> bool:
        """Handle incoming packet from wire."""
        if packet.ttl <= 0:
            return False
            
        # Deduplication happens in store.add()
        # In Mode B, store.add() might trigger eviction of OTHER packets via policy
        stored = self.store.add(packet)
        return stored

    def generate_manifest(self) -> Set[str]:
        """Stage 1: What do I have?"""
        if not self._is_transmission_allowed():
            if self.outbound_monitor: self.outbound_monitor("generate_manifest", 0) # Log suppression
            return set()
            
        return set(self.store.get_all_ids())

    def process_peer_manifest(self, peer_manifest: Set[str]) -> List[Packet]:
        """Stage 2: Calculate Delta (What peer needs from me)."""
        to_send = []
        my_ids = set(self.store.get_all_ids())
        
        # Peer is missing these
        missing_on_peer = my_ids - peer_manifest
        
        for msg_id in missing_on_peer:
            pkt = self.store.get(msg_id)
            if pkt:
                # RELAY LOGIC: Decrement TTL before sending
                if pkt.ttl > 1:
                    to_send.append(pkt)
        
        # EXTENSION POINT: Sort by priority (Mode B would jump queue here)
        to_send.sort(key=self._get_sync_priority, reverse=True)
        
        if not self._is_transmission_allowed():
             # Logic ran, but emission blocked by hardware state
             if self.outbound_monitor: self.outbound_monitor("process_peer_manifest", len(to_send))
             return []
             
        return to_send

    def _get_sync_priority(self, packet: Packet) -> int:
        """
        Extension Point for Mode B.
        Higher integer = send first.
        """
        if hasattr(self.policy, 'get_priority'):
            return self.policy.get_priority(packet)
        return 0

    def sync_with_peer(self, peer: 'ProtocolEngine'):
        """
        Simulate a bidirectional sync.
        """
        # 1. Exchange Manifests
        my_manifest = self.generate_manifest()
        peer_manifest = peer.generate_manifest()
        
        # 2. Calculate Deltas
        pkts_to_peer = self.process_peer_manifest(peer_manifest)
        pkts_to_me = peer.process_peer_manifest(my_manifest)
        
        # 3. Transfer (Simulate Wire)
        print(f"Sync: Sending {len(pkts_to_peer)} pkts to peer, Receiving {len(pkts_to_me)} pkts.")
        
        for pkt in pkts_to_peer:
            wire_pkt = Packet(pkt.version, pkt.ttl - 1, pkt.flags, pkt.target_id, pkt.iv, pkt.payload)
            peer.receive_packet(wire_pkt)
            
        for pkt in pkts_to_me:
             wire_pkt = Packet(pkt.version, pkt.ttl - 1, pkt.flags, pkt.target_id, pkt.iv, pkt.payload)
             self.receive_packet(wire_pkt)
