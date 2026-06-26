import socket
import json
import random
import time
import sys

def simulate_compiler_stream():
    """
    Simulates the LLVM Machine Register Allocator emitting Graph traits
    via IPC/RPC to external Machine Learning heuristics for APX injection.
    """
    print(">>> Starting LLVM Compiler Mock Streamer...")
    
    try:
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.connect(('127.0.0.1', 8000))
        print("[*] Connected to ML-ISel Policy Agent on localhost:8000")
        
        # Simulate compilation over 5000 CSmith BasicBlocks
        for iteration in range(5000):
            # Features: [Nodes, MaxInterferenceEdges, CurrentRegisterPressure, UsesFlags]
            nodes = random.randint(10, 150)
            interference = random.randint(0, 40)
            pressure = random.randint(0, 31) # Threshold for EGPR spilling
            uses_flags = random.randint(0, 1) # Does subsequent inst consume EFLAGS?
            
            state_payload = {
                "iteration": iteration,
                "features": [nodes, interference, pressure, uses_flags]
            }
            
            # 1. Send simulated graph constraints to the RL Model
            client.sendall(json.dumps(state_payload).encode('utf-8'))
            
            # 2. Receive the RL Agent's decision (0=Legacy, 1=APX)
            action_data = client.recv(1024)
            action_payload = json.loads(action_data.decode('utf-8'))
            action = action_payload['action']
            
            # 3. Simulate compiler outcome & calculate reward
            reward = 0
            # Condition 1: If APX (1) is chosen, but flags are consumed, that's a SEVERE error.
            if action == 1 and uses_flags == 1:
                reward = -5.0
            # Condition 2: If APX is chosen correctly, and pressure is high, excellent!
            elif action == 1 and uses_flags == 0 and pressure >= 16:
                reward = 2.0
            # Condition 3: If APX is chosen unnecessarily (low pressure)
            elif action == 1 and pressure < 16:
                reward = -0.5
            # Condition 4: If Legacy is chosen safely
            elif action == 0 and uses_flags == 1:
                reward = 1.0 # Standard correct mapping
            elif action == 0 and uses_flags == 0 and pressure >= 16:
                reward = -2.0 # Missed an APX optimization opportunity!
                
            # 4. Send reward back so the RL Agent can learn
            reward_payload = {"reward": reward}
            client.sendall(json.dumps(reward_payload).encode('utf-8'))
            
            # Small delay for safety
            time.sleep(0.001)
            
        print(">>> Compilation Stream complete! AI Model should now favor APX natively.")
        client.close()
        
    except ConnectionRefusedError:
        print("Error: Could not connect. Ensure ml_isel_agent.py is running first!")

if __name__ == "__main__":
    simulate_compiler_stream()
