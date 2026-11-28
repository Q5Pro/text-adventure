#!/usr/bin/env python3
# Made in discord.gg/codeshare · astra-dev.com.tr
"""JSON-driven text adventure engine."""
import argparse
import json
import os
import sys

SAVE_FILE = "savegame.json"
DIRS = {"n": "north", "s": "south", "e": "east", "w": "west", "u": "up", "d": "down"}


class Game:
    def __init__(self, world):
        self.world = world
        self.room = world["start"]
        self.inventory = []
        self.room_items = {k: list(v.get("items", [])) for k, v in world["rooms"].items()}
        self.unlocked = set()
        self.moves = 0

    def say(self, text):
        print(text)

    def describe(self):
        r = self.world["rooms"][self.room]
        self.say(f"\n== {r['name']} ==\n{r['description']}")
        items = self.room_items[self.room]
        if items:
            self.say("You see: " + ", ".join(self.world["items"][i]["name"] for i in items))
        self.say("Exits: " + ", ".join(r.get("exits", {})))

    def find_item(self, word, pool):
        for i in pool:
            if word in (i, self.world["items"][i]["name"].lower()):
                return i
        return None

    def go(self, direction):
        direction = DIRS.get(direction, direction)
        exits = self.world["rooms"][self.room].get("exits", {})
        if direction not in exits:
            return self.say("You can't go that way.")
        dest = exits[direction]
        lock = self.world.get("locks", {}).get(f"{self.room}:{direction}")
        if lock and lock["key"] not in self.unlocked:
            return self.say(lock["message"])
        self.room = dest
        self.moves += 1
        self.describe()

    def take(self, word):
        item = self.find_item(word, self.room_items[self.room])
        if not item:
            return self.say("There's no such thing here.")
        if self.world["items"][item].get("fixed"):
            return self.say("It won't budge.")
        self.room_items[self.room].remove(item)
        self.inventory.append(item)
        self.say(f"Taken: {self.world['items'][item]['name']}.")

    def drop(self, word):
        item = self.find_item(word, self.inventory)
        if not item:
            return self.say("You don't have that.")
        self.inventory.remove(item)
        self.room_items[self.room].append(item)
        self.say("Dropped.")

    def use(self, word):
        item = self.find_item(word, self.inventory)
        if not item:
            return self.say("You don't have that.")
        for key, lock in self.world.get("locks", {}).items():
            if lock["key"] == item and key.startswith(self.room + ":"):
                self.unlocked.add(item)
                return self.say(lock["unlock_message"])
        self.say(self.world["items"][item].get("use", "Nothing happens."))

    def examine(self, word):
        item = self.find_item(word, self.inventory + self.room_items[self.room])
        self.say(self.world["items"][item]["description"] if item else "You don't see that.")

    def won(self):
        goal = self.world["goal"]
        return self.room == goal["room"] and goal["item"] in self.inventory

    def save(self):
        state = {"room": self.room, "inventory": self.inventory, "room_items": self.room_items,
                 "unlocked": sorted(self.unlocked), "moves": self.moves}
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f)
        self.say("Game saved.")

    def load(self):
        if not os.path.exists(SAVE_FILE):
            return self.say("No saved game.")
        with open(SAVE_FILE, encoding="utf-8") as f:
            s = json.load(f)
        self.room, self.inventory, self.room_items = s["room"], s["inventory"], s["room_items"]
        self.unlocked, self.moves = set(s["unlocked"]), s["moves"]
        self.say("Game loaded.")
        self.describe()

    def handle(self, line):
        words = line.lower().split()
        if not words:
            return True
        verb, rest = words[0], " ".join(words[1:])
        if verb in DIRS or verb in DIRS.values():
            self.go(verb)
        elif verb == "go":
            self.go(rest)
        elif verb in ("look", "l"):
            self.describe()
        elif verb in ("take", "get"):
            self.take(rest)
        elif verb == "drop":
            self.drop(rest)
        elif verb == "use":
            self.use(rest)
        elif verb in ("examine", "x"):
            self.examine(rest)
        elif verb in ("inventory", "i"):
            names = [self.world["items"][i]["name"] for i in self.inventory]
            self.say("You carry: " + (", ".join(names) or "nothing"))
        elif verb == "save":
            self.save()
        elif verb == "load":
            self.load()
        elif verb == "help":
            self.say("look, go <dir>, n/s/e/w/u/d, take, drop, use, examine, inventory, save, load, quit")
        elif verb in ("quit", "q"):
            return False
        else:
            self.say("I don't understand that.")
        if self.won():
            self.say(f"\n{self.world['goal']['message']}\nFinished in {self.moves} moves.")
            return False
        return True


def main():
    ap = argparse.ArgumentParser(description="Play a text adventure")
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--world", default=os.path.join(here, "world.json"))
    a = ap.parse_args()
    try:
        with open(a.world, encoding="utf-8") as f:
            world = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"error: {e}")
        return 1
    g = Game(world)
    print(world.get("intro", ""))
    g.describe()
    try:
        while g.handle(input("\n> ")):
            pass
    except (EOFError, KeyboardInterrupt):
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
