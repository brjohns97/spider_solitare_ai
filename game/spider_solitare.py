# spider_solitare.py
import random
import sys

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
    def __init__(self, suits, num_stacks=8):
        #self.seed = 6537972638040711279
        self.seed = random.randrange(sys.maxsize)
        self.cards = []
        for _ in range(num_stacks//len(suits)):
            for suit in suits:
                for rank in range(1, 14):
                    self.cards.append(Card(suit, rank))

    def shuffle(self):
        random.seed(self.seed)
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

    def __repr__(self):
        return str(self.cards)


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
    def __init__(self, suits=("S")):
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

    # -----------------------------
    # Check the stack to see if it is legal to move (not checking the column it is moving to)
    # -----------------------------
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
        moving_cards = source.cards[start_index:]

        if source.top() is None:
            return False

        if not moving_cards:
            return False

        if not self.is_valid_sequence(moving_cards):
            return False

        if dest.cards:
            top = dest.top()
            if top is not None and top.rank != moving_cards[0].rank + 1:
                return False
        
        return True

    # -----------------------------
    # Moves
    # -----------------------------
    def move(self, from_col, to_col, start_index, force_move=0):

        if not force_move and not self.can_move(from_col, to_col, start_index):
            return False

        source = self.state.columns[from_col]
        dest = self.state.columns[to_col]

        dest.add_cards(source.remove_from(start_index))

        if source.cards and not source.top().face_up:
            source.top().face_up = True

        self.check_completed(dest)
        return True

    def deal_from_stock(self):
        if len(self.state.stock) < 10:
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
            if card.suit != suit or card.rank != expected_rank or card.face_up != True:
                return False
            expected_rank -= 1

        column.cards = cards[:-13]
        self.state.completed_stacks += 1
        return True

    # -----------------------------
    # Debug / Display
    # -----------------------------
    def print_board(self):
        # Print column headers
        headers = "Column: " + "".join(f"{i:^7}" for i in range(10))
        print(headers)

        # Find max column height
        max_height = max(len(col.cards) for col in self.state.columns)

        # Print rows top-down
        for row in range(max_height):
            line = " " * 8  # spacing under 'Column:' label
            for col in self.state.columns:
                if row < len(col.cards):
                    card = col.cards[row]
                    line += f"{str(card):^7}"
                else:
                    line += " " * 7
            print(line)

        print(f"Stock size: {len(self.state.stock)}")
        print(f"Completed sequences: {self.state.completed_stacks}")


    # -----------------------------
    # Find all possible moves. Format: (from_col, to_col, start_index)... source rank, dest rank
    # -----------------------------
    def get_possible_moves(self):
        moves = []

        for from_col in range(10):
            source = self.state.columns[from_col]

            # Try every possible starting index in this column
            for start_index in range(len(source.cards)):
                # Only consider face-up starting points
                if not source.cards[start_index].face_up:
                    continue

                for to_col in range(10):
                    if from_col == to_col:
                        continue
                    
                    dest = self.state.columns[to_col]

                    if self.can_move(from_col, to_col, start_index):
                        dest_top = dest.top()
                        dest_rank = None
                        if dest_top:
                            dest_rank = dest_top.rank
                        #moves.append((from_col, to_col, start_index, source.cards[start_index].rank, dest_rank))
                        moves.append((from_col, to_col, start_index))
        return moves

    def encode_state(self):
        state = []

        for col in self.state.columns:
            for card in col.cards:
                state.extend([
                    card.rank / 13.0,
                    hash(card.suit) % 4 / 4.0,
                    1.0 if card.face_up else 0.0
                ])

            # pad column to fixed size (important!)
            for _ in range(20 - len(col.cards)):
                state.extend([0, 0, 0])

        # stock + completed stacks
        state.append(len(self.state.stock) / 50.0)
        state.append(self.state.completed_stacks / 8.0)

        return state