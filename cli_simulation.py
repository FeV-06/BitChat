import sys
import os
import time
import threading
import select
import tty
import termios
from typing import Dict

from protocol_engine import ProtocolEngine, Packet
from policies import ModeAPolicy, ModeBPolicy
from replay_observer import ReplayMonitor, DebugProtocolEngine

# --- UI State ---
class CLIState:
    def __init__(self):
        self.monitor = ReplayMonitor()
        # Use Debug Wrapper by default (it's passive unless UI exposes it)
        # Actually plan said: "Initialize DebugProtocolEngine... Render Logic checks debug_mode"
        self.engine = DebugProtocolEngine(policy=ModeAPolicy(), monitor=self.monitor)
        self.mode = "A" 
        self.peers_nearby = False
        self.simulated_time = time.time()
        self.message_status: Dict[str, Dict] = {} 
        self.running = True
        self.debug_mode = False

sim = CLIState()

# --- Helpers ---
def get_ui_view(msg_id, pkt):
    """
    Transforms internal state to UI Contract descriptors.
    Strictly forbids 'Sending' or effort-based verbs.
    """
    meta = sim.message_status.get(msg_id, {})
    p_state = meta.get("protocol_state", "Queued")
    created_at = meta.get("timestamp", sim.simulated_time)
    
    # Contract: Mode B Countdown (Validity Window)
    if sim.mode == "B":
        elapsed = sim.simulated_time - created_at
        remaining = 600 - elapsed
        
        if remaining <= 0:
            return "VALIDITY: EXPIRED (Context Loss)"
            
        if p_state == "Beaming":
             # Wait, "Beaming" implies effort. 
             # Contract says: "Countdown must represent message validity window, not retry or effort"
             # New Term: "ACTIVE" or "VALID"
             min_rem = int(remaining // 60)
             sec_rem = int(remaining % 60)
             return f"VALIDITY: {min_rem}:{sec_rem:02d} remaining"
             
    # Mode A
    if p_state == "Offloaded":
        return "STATUS: OFFLOADED (In Mesh)"
        
    return f"STATUS: {p_state.upper()}"

def render_screen():
    # ANSI Clear Screen
    print("\033[H\033[J", end="")
    
    print("="*60)
    print("      BLE MESH PROTOCOL VIEW (NON-NETWORKED)      ")
    print("="*60)
    print("DISCLAIMER: UI reflects protocol state only.") 
    print("UI never infers delivery, retries, or effort.")
    print("-" * 60)
    
    # Environment
    peer_str = "CONNECTED" if sim.peers_nearby else "ISOLATED"
    time_str = time.strftime('%H:%M:%S', time.localtime(sim.simulated_time))
    print(f"ENVIRONMENT: {peer_str} | TIME: {time_str}")
    print(f"ACTIVE MODE: {sim.mode} ({'REACH' if sim.mode=='A' else 'LOCAL'})")
    print("-" * 60)
    
    # Messages
    all_ids = sim.engine.store.get_all_ids()
    sorted_ids = sorted(all_ids, key=lambda mid: sim.message_status.get(mid, {}).get("timestamp", 0))

    if not sorted_ids:
        print("[No protocol objects in store]")
    
    for mid in sorted_ids:
        pkt = sim.engine.store.get(mid)
        if not pkt: continue # Expired/Evicted
        
        ui_txt = get_ui_view(mid, pkt)
        content = pkt.payload.decode('utf-8', errors='ignore')
        
        # Color coding (ANSI)
        # Mode A = Cyan, Mode B = Yellow/Red
        color = "\033[36m" if sim.mode == "A" else "\033[33m"
        reset = "\033[0m"
        
        if "EXPIRED" in ui_txt:
            color = "\033[31m" # Red
        
        if "EXPIRED" in ui_txt:
            color = "\033[31m" # Red
        
        hint = ""
        if sim.debug_mode:
            h = sim.monitor.get_hints(mid)
            if h:
                hint = f" \033[35m{h}" # Magenta
        
        print(f"{color}[{mid[:6]}] {content:<20} | {ui_txt}{hint}{reset}")

    print("="*60)
    print("KEYS: [Space] Command Mode | [d] Toggle Debug | [t] Toggle Peer | [q] Quit")

def input_loop():
    # Save terminal settings
    old_settings = termios.tcgetattr(sys.stdin)
    try:
        tty.setcbreak(sys.stdin.fileno())
        
        while sim.running:
            render_screen()
            
            # Wait for input with timeout (refresh rate)
            if sys.stdin in select.select([sys.stdin], [], [], 0.5)[0]:
                c = sys.stdin.read(1)
                
                if c.lower() == 'q':
                    sim.running = False
                elif c.lower() == 'd':
                    sim.debug_mode = not sim.debug_mode
                elif c.lower() == 't':
                     # Toggle Peer Short-cut
                     process_command("toggle")
                elif c == ' ':
                    # Enter Command Mode
                    # Restore terminal to cooked mode for input()
                    termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                    
                    print("\n[COMMAND MODE] (Enter command, blank to cancel)")
                    try:
                        cmd = input("CMD > ").strip()
                        if cmd:
                            process_command(cmd)
                    except EOFError:
                        pass
                        
                    # Back to cbreak
                    tty.setcbreak(sys.stdin.fileno())
            else:
                 # Timeout -> Refresh loop continues
                 pass
                 
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        print("\nSimulation Terminated.")

def process_command(line):
    parts = line.split(" ", 2)
    cmd = parts[0].lower()
    
    if cmd == "quit":
        sim.running = False
        return

    if cmd == "toggle":
        sim.peers_nearby = not sim.peers_nearby
        # State Transition Logic (Mocking the Protocol Engine's callbacks)
        if sim.peers_nearby:
            for mid, meta in sim.message_status.items():
                if meta['protocol_state'] == 'Queued':
                    meta['protocol_state'] = 'Offloaded'
    
    elif cmd == "debug":
        if len(parts) > 1:
            sim.debug_mode = (parts[1].lower() == "on")
    
    elif cmd == "step":
        sec = int(parts[1]) if len(parts) > 1 else 60
        sim.simulated_time += sec
        
    elif cmd == "send":
        # Syntax: send <mode> <msg>
        if len(parts) < 3: return
        mode_char = parts[1].upper()
        content = parts[2]
        
        # Mode Switching
        if mode_char == "A":
            sim.mode = "A"
            sim.engine.policy = ModeAPolicy()
        else:
            sim.mode = "B"
            sim.engine.policy = ModeBPolicy()
            
        # Contract: Fail Fast if Isolated (Mode B)
        if sim.mode == "B" and not sim.peers_nearby:
             # We log this refusal but do NOT create a packet
             # Or we create it and mark it rejected?
             # "UI must never decide... UI only renders states emitted by protocol"
             # So Protocol Engine would reject it?
             # Verify verify_mode_b.py: "Mode B rejected due to No Signal".
             # Actually verify_ui_behavior checked status code 400.
             # Here we print an error event.
             print("\n[PROTOCOL REJECTION] No Signal for Mode B ingress.")
             time.sleep(1)
             return

        target = b"TARGET__"
        pkt = sim.engine.create_message(target, content.encode())
        sim.engine.receive_packet(pkt)
        
        sim.message_status[pkt.message_id] = {
            "protocol_state": "Queued" if sim.mode == "A" else "Beaming",
            "timestamp": sim.simulated_time
        }
        
        # Immediate Offload Simulation
        if sim.peers_nearby:
            sim.message_status[pkt.message_id]["protocol_state"] = "Offloaded"

if __name__ == "__main__":
    try:
        input_loop()
    except KeyboardInterrupt:
        pass
