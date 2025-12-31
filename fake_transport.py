from protocol_engine import ProtocolEngine, Packet
from ble_mesh_core import ConstraintType, ConstraintStatus

class FakeTransportAdapter:
    """
    Deterministic Transport Simulator.
    Replaces BleTransportAdapter for integration testing.
    """
    def __init__(self, engine: ProtocolEngine):
        self.engine = engine
        self.outbound_calls = [] # Captures (method, data)
        
        # Hook Engine's Outbound Monitor
        self.engine.set_outbound_monitor(self._monitor_callback)
        
    def _monitor_callback(self, method: str, count: int):
        self.outbound_calls.append((method, count))
        
    # --- Harness Controls ---
    
    def simulate_constraint(self, c_type: ConstraintType, status: ConstraintStatus):
        """Injects a system constraint change."""
        self.engine.on_system_constraint(c_type, status)

    def inject_packet(self, packet: Packet):
        """Simulates receiving a packet from the wire."""
        self.engine.receive_packet(packet)
        
    def clear_calls(self):
        self.outbound_calls = []
        
    def get_last_outbound(self):
        if not self.outbound_calls: return None
        return self.outbound_calls[-1]
