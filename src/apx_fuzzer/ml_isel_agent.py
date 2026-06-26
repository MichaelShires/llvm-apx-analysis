import sys
import json
import socket
import select
try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.distributions.categorical import Categorical
except ImportError:
    print("Error: PyTorch not installed. Run 'pip3 install torch numpy'")
    sys.exit(1)

# RL Actor-Critic Agent for APX Register Allocation
class ApxHeuristicModel(nn.Module):
    def __init__(self, input_size=4, hidden_size=64, output_classes=2):
        super(ApxHeuristicModel, self).__init__()
        # Input features: [Nodes, MaxInterferenceEdges, CurrentRegisterPressure, UsesFlags]
        # Output Action: 0 (Spill/Legacy), 1 (Assign APX EGPR %r16-%r31)
        self.network = nn.Sequential(
            nn.Linear(input_size, hidden_size),
            nn.ReLU(),
            nn.Linear(hidden_size, hidden_size // 2),
            nn.ReLU(),
            nn.Linear(hidden_size // 2, output_classes)
        )

    def forward(self, x):
        logits = self.network(x)
        return logits

def rpc_server_loop():
    print(">>> Starting ML-Guided Register Allocation Model Server...")
    print(">>> Listening on localhost:8000 for LLVM MachineRegisterInfo Graphs...")
    
    model = ApxHeuristicModel()
    optimizer = optim.Adam(model.parameters(), lr=0.01)
    
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('127.0.0.1', 8000))
    server.listen(1)
    
    try:
        conn, addr = server.accept()
        print(f"[*] LLVM Compiler Pipeline connected from {addr}")
        
        while True:
            # Receive basic block state from LLVM
            data = conn.recv(1024)
            if not data: break
                
            payload = json.loads(data.decode('utf-8'))
            
            # Phase 1: Forward Pass (Inference)
            features = payload['features'] 
            tensor_obs = torch.tensor(features, dtype=torch.float32).unsqueeze(0)
            
            logits = model(tensor_obs)
            m = Categorical(logits=logits)
            action = m.sample()
            
            # Send Action back to LLVM
            response = {"action": action.item()}
            conn.sendall(json.dumps(response).encode('utf-8'))
            
            # Phase 2: Receive Reward (LLVM evaluates allocation success)
            reward_data = conn.recv(1024)
            if not reward_data: break
            reward_payload = json.loads(reward_data.decode('utf-8'))
            reward = reward_payload['reward']
            
            # Phase 3: Train Agent (Policy Gradient step)
            optimizer.zero_grad()
            loss = -m.log_prob(action) * float(reward) # Simple REINFORCE optimization
            loss.backward()
            optimizer.step()
            
            if payload.get('iteration', 0) % 500 == 0:
                print(f"  [Iter {payload['iteration']}] Loss: {loss.item():.4f} | Reward Phase: {reward} | Alloc APX: {action.item()}")
                
    except KeyboardInterrupt:
        print("\nModel shutdown.")
    finally:
        server.close()
        print(">>> Model Server Terminated. Training Weights Retained.")

if __name__ == "__main__":
    rpc_server_loop()
