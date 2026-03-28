import random
import torch
import torch.nn as nn
import torch.optim as optim

# -----------------------------
# Card
# -----------------------------
class Card:
    def __init__(self, suit, rank, face_up=False):
        self.suit = suit
        self.rank = rank
        self.face_up = face_up

    def __repr__(self):
        ranks = {1: "A", 11: "J", 12: "Q", 13: "K"}
        r = ranks.get(self.rank, str(self.rank))
        return f"{r}{self.suit}{'↑' if self.face_up else '↓'}"


# -----------------------------
# Deck
# -----------------------------
class Deck:
    def __init__(self, suits=("S",), num_stacks=8):
        self.cards = []
        for _ in range(num_stacks):
            for suit in suits:
                for rank in range(1, 14):
                    self.cards.append(Card(suit, rank))

    def shuffle(self):
        random.shuffle(self.cards)

    def deal(self):
        return self.cards.pop()


# -----------------------------
# Column
# -----------------------------
class Column:
    def __init__(self):
        self.cards = []

    def add_cards(self, cards):
        self.cards.extend(cards)

    def top(self):
        return self.cards[-1] if self.cards else None

    def remove_from(self, index):
        moved = self.cards[index:]
        self.cards = self.cards[:index]
        return moved


# -----------------------------
# Game State
# -----------------------------
class GameState:
    def __init__(self):
        self.columns = [Column() for _ in range(10)]
        self.stock = []
        self.completed_stacks = 0


# -----------------------------
# Spider Solitaire Engine
# -----------------------------
class SpiderSolitaire:
    def __init__(self, suits=("S",)):
        self.deck = Deck(suits=suits)
        self.deck.shuffle()
        self.state = GameState()
        self.deal_initial()

    def deal_initial(self):
        for i in range(10):
            num_cards = 6 if i < 4 else 5
            for j in range(num_cards):
                card = self.deck.deal()
                if j == num_cards - 1:
                    card.face_up = True
                self.state.columns[i].cards.append(card)

        self.state.stock = self.deck.cards
        self.deck.cards = []

    def is_valid_sequence(self, cards):
        for i in range(len(cards) - 1):
            if not cards[i].face_up or not cards[i + 1].face_up:
                return False
            if cards[i].suit != cards[i + 1].suit:
                return False
            if cards[i].rank != cards[i + 1].rank + 1:
                return False
        return True

    def can_move(self, from_col, to_col, start_index):
        source = self.state.columns[from_col]
        dest = self.state.columns[to_col]

        if start_index >= len(source.cards):
            return False

        moving_cards = source.cards[start_index:]

        if not moving_cards:
            return False

        if not all(card.face_up for card in moving_cards):
            return False

        if not self.is_valid_sequence(moving_cards):
            return False

        if dest.cards:
            if dest.top().rank != moving_cards[0].rank + 1:
                return False

        return True

    def move(self, from_col, to_col, start_index):
        if not self.can_move(from_col, to_col, start_index):
            return False, False

        source = self.state.columns[from_col]
        dest = self.state.columns[to_col]

        moved = source.remove_from(start_index)
        dest.add_cards(moved)

        flipped = False
        if source.cards and not source.top().face_up:
            source.top().face_up = True
            flipped = True

        completed_before = self.state.completed_stacks
        self.check_completed(dest)
        completed_after = self.state.completed_stacks

        return True, flipped, (completed_after - completed_before)

    def deal_from_stock(self):
        if len(self.state.stock) < 10:
            return False

        if any(len(col.cards) == 0 for col in self.state.columns):
            return False

        for col in self.state.columns:
            card = self.state.stock.pop()
            card.face_up = True
            col.cards.append(card)
            self.check_completed(col)

        return True

    def check_completed(self, column):
        cards = column.cards
        if len(cards) < 13:
            return False

        last_13 = cards[-13:]
        suit = last_13[0].suit
        expected_rank = 13

        for card in last_13:
            if card.suit != suit or card.rank != expected_rank or not card.face_up:
                return False
            expected_rank -= 1

        column.cards = cards[:-13]
        self.state.completed_stacks += 1
        return True

    def encode_state(self):
        state = []

        for col in self.state.columns:
            for card in col.cards:
                if card.face_up:
                    state.extend([
                        card.rank / 13.0,
                        (ord(card.suit) % 4) / 4.0,
                        1.0
                    ])
                else:
                    state.extend([-1.0, -1.0, 0.0])

            for _ in range(20 - len(col.cards)):
                state.extend([0.0, 0.0, 0.0])

        state.append(len(self.state.stock) / 50.0)
        state.append(self.state.completed_stacks / 8.0)

        return state

    def get_all_actions(self):
        actions = []

        for i in range(10):
            for j in range(10):
                if i == j:
                    continue
                for k in range(len(self.state.columns[i].cards)):
                    if self.can_move(i, j, k):
                        actions.append((i, j, k))

        if self.can_deal_stock():
            actions.append(("deal_stock",))

        return actions

    def can_deal_stock(self):
        if len(self.state.stock) < 10:
            return False
        if any(len(col.cards) == 0 for col in self.state.columns):
            return False
        return True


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
            actions = env.game.get_all_actions()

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
