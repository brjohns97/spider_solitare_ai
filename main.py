from game.spider_solitare import SpiderSolitaire
import random
import torch
import torch.nn as nn
import torch.optim as optim
import time

# -----------------------------
# Environment
# -----------------------------
class SpiderEnv:
    def __init__(self):
        self.reset()

    def reset(self):
        self.game = SpiderSolitaire()
        self.visited = set()
        self.steps = 0
        return self.game.encode_state()

    def step(self, action):
        self.steps += 1
        reward = -0.01  # step penalty

        if action == ("deal_stock",):
            success = self.game.deal_from_stock()
            flipped = False
            completed = 0
        else:
            success, flipped, completed = self.game.move(*action)

        if not success:
            return self.game.encode_state(), -1, False

        if flipped:
            reward += 1

        reward += completed * 10

        state = tuple(self.game.encode_state())
        if state in self.visited:
            reward -= 2
        else:
            self.visited.add(state)

        done = False
        if self.game.state.completed_stacks == 8:
            reward += 100
            done = True

        if self.steps > 500:
            done = True

        return self.game.encode_state(), reward, done

# -----------------------------
# DQN
# -----------------------------
class DQN(nn.Module):
    def __init__(self, input_size, output_size):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_size, 512),
            nn.ReLU(),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Linear(256, output_size)
        )

    def forward(self, x):
        return self.net(x)


# -----------------------------
# Training Loop (basic)
# -----------------------------
if __name__ == "__main__":
    env = SpiderEnv()

    state_size = len(env.reset())
    max_actions = 200

    model = DQN(state_size, max_actions)
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    for episode in range(100):
        state = torch.tensor(env.reset(), dtype=torch.float32)
        done = False

        while not done:
            actions = env.game.get_possible_moves()

            if not actions:
                break

            q_values = model(state)

            action_id = random.randint(0, len(actions) - 1)
            action = actions[action_id]

            next_state, reward, done = env.step(action)
            next_state = torch.tensor(next_state, dtype=torch.float32)

            target = reward
            prediction = q_values[action_id]

            loss = (prediction - target) ** 2

            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            state = next_state

        print(f"Episode {episode} complete")
