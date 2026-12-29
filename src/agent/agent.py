import random
import math

from environment.moves import possible_moves, current_screen
try:
    from gamedata.game import new_game
except ModuleNotFoundError:
    from sample_game.game import new_game
from environment.gamestate import GameState
from environment.location import ShopLocation
from environment.types import StatName
from environment.moves import Move

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

# Several exploration routes can be taken here, but these can be summarized in 2 questions :
# What kind of NN architecture answers the question the best (with what architecture do we get the best results on the game), activations
#   are also part of this question because the choice of ReLU, tanh is part of the architecture
# What kind of weights and biases for a given Neural nework answers the question the best ?
# Starting with a fixed Neural Network and working on the weights and biases of that NN is the current path.
# After that we could try to implement different NN structures (that get partially/fully optimized), compare and mutated to see how they evolve.

# Interesting paper on the matter : https://arxiv.org/pdf/1711.09846 (Population Based Training of Neural Networks)
# Papers and documentions sometimes refer to 2-Layers MLP 
# (One comment under this post does to : https://www.reddit.com/r/reinforcementlearning/comments/hm24la/how_to_choose_network_architecture_and_parameters/)
class InvokeEndResultError(Exception):
    pass

class Agent():
    """
    Class implementing an agent capable of interacting with the World of horror game engine created
    """
    fitness : float
    end_state : GameState

    def __init__(self, seed:int|None = None):
        self.seed = seed
        self.state = new_game(seed=self.seed)
        self.shown_turn = 0
        self.in_shop = False
        self.stats = {"REA" : [], "STA" : [], "DOOM" : [], "CHA" : [], "STR" : [], "LCK" : [], 
                      "DEX" : [], "KNW" : [], "PER" : [], "EXP" : [], "FUNDS" : [], "NB_ITEMS" : [], "NB_CURSES" : [],
                      "NB_ALLIES" : [], "NB_INJURIES" : [], "NB_SPELLS" : [], "NB_MYSTERIES_SOLVED" : [],
                      "NB_ENEMIES_SLAIN" : [], "NB_PERK" : []}
        self.current_step_stats = None
        self.rng_move_selector = random.Random(self.seed)
        self.log = ""
        self.current_weights = {}

    def compute_fitness(self) -> float:
        self.get_current_step_stats()
        if not self.current_step_stats:
            raise ValueError("No step has been ran in this current run.")

        mysteries = self.current_step_stats["NB_MYSTERIES_SOLVED"]
        # Get the steps of the current mystery.
        if self.state.mystery is not None:
            mysteries += self.state.mystery.step_index / len(self.state.mystery.route)

        fitness = 250 * mysteries + 0.1 * self.current_step_stats["EXP"] \
                  + 2 * self.current_step_stats["NB_ENEMIES_SLAIN"] - 0.3 * self.current_step_stats["DOOM"] \
                  + 0.3 * (self.current_step_stats["NB_ALLIES"] - self.stats["NB_ALLIES"][0]) \
                  + 0.2 * (self.current_step_stats["NB_SPELLS"] - self.stats["NB_SPELLS"][0]) \
                  + 0.3 * self.current_step_stats["NB_PERK"] \
                  - 3 * (self.current_step_stats["NB_INJURIES"] - self.stats["NB_INJURIES"][0]) \
                  - 3 * (self.current_step_stats["NB_CURSES"] - self.stats["NB_CURSES"][0]) \
                  + 0.2 * (self.current_step_stats["NB_ITEMS"] - self.stats["NB_ITEMS"][0]) \
                  - 0.3 * (self.stats["REA"][0] - self.current_step_stats["REA"])  \
                  - 0.3 * (self.stats["STA"][0] - self.current_step_stats["STA"]) \
                  + 0.3 * (self.current_step_stats["STR"] - self.stats["STR"][0]) \
                  + 0.3 * (self.current_step_stats["DEX"] - self.stats["DEX"][0]) \
                  + 0.3 * (self.current_step_stats["PER"] - self.stats["PER"][0]) \
                  + 0.3 * (self.current_step_stats["KNW"] - self.stats["KNW"][0]) \
                  + 0.3 * (self.current_step_stats["CHA"] - self.stats["CHA"][0]) \
                  + 0.3 * (self.current_step_stats["LCK"] - self.stats["LCK"][0])

        if self.state.end_reason == "victory":
            fitness += 500
        elif self.state.end_reason == "death" or self.state.end_reason == "doom":
            fitness += -500
        elif self.state.end_reason == "max_turn":
            fitness -= 2000

        return fitness

    def get_metrics_step(self) -> None:
        character = self.state.character
        for stat in StatName:
            self.stats[stat.value].append(character.stat(stat))
        self.stats["NB_CURSES"].append(len(character.curses))
        self.stats["EXP"].append(character.total_exp_gained) # what was spent on levels still counts
        self.stats["NB_ALLIES"].append(len(character.allies))
        self.stats["NB_INJURIES"].append(len(character.injuries))
        self.stats["NB_SPELLS"].append(len(character.spells))
        self.stats["NB_PERK"].append(len(character.perks))
        self.stats["NB_ITEMS"].append(len(character.equipped_items() + character.inventory))
        self.stats["NB_MYSTERIES_SOLVED"].append(len(self.state.completed_mysteries))
        self.stats["NB_ENEMIES_SLAIN"].append(self.state.enemies_slain)
        self.stats["FUNDS"].append(self.state.character.funds)

    def get_current_step_stats(self) -> None:
        self.current_step_stats = {key : value[-1] for key, value in self.stats.items() if value}

    def run(self, max_turns:int = 500, verbose: bool = False) -> None:
        turn = 0
        self.get_metrics_step()
        while not self.state.is_over and turn < max_turns:
            if verbose:
                self.log_screen() # before select_move, which can write in the log too
            move = self.select_move(self.state)  
            if verbose:
                self.log_run(move, turn)
            move.play(self.state)
            self.get_metrics_step()
            turn += 1    
        if turn >= max_turns:
            self.state.end_reason = "max_turn"

    def select_move(self, state) -> Move:
        """
        to be defined per training strategy. Default one if a strategy isn't given will be random.
        """ 
        move = self.rng_move_selector.choice(possible_moves(state))
        return move

    def log_screen(self):
        """Writes what the agent sees before choosing its move : the event and its choices, the items of the shop, or the fight."""
        if not isinstance(self.state.location, ShopLocation):
            self.in_shop = False

        if current_screen(self.state) == "event":
            self.log += "\n"
            self.log += self.state.scene.text + "\n"     
            for choice in possible_moves(self.state):
                self.log += f"- {choice.text} \n"
            
        elif isinstance(self.state.location, ShopLocation) and not self.in_shop:
            self.in_shop = True
            self.log += "\n"
            shop_items = self.state.location.visible_offer(self.state)
            for item in shop_items:
                self.log += f"- Item : {item[0].name}, Price : {item[1]} \n"
            self.log += "\n"
        elif self.state.battle is not None:
            turn = (self.state.battle, self.state.battle.turn)
            if turn != self.shown_turn:
                self.shown_turn = turn
                self.log += f"\n {self.state.battle} \n"

    def log_run(self, move, state_turn):
        if move.kind == "reroll":
            self.in_shop = False # the items change : they have to be written again
        self.log += f"[Turn {state_turn}] Agent (STA : {self.state.character.current_stats.STA}, REA : {self.state.character.current_stats.REA}, DOOM : {self.state.character.current_stats.DOOM}%) decided to : {move.text} \n"


    def plot_metrics(self, path:str|None = None) -> None:
        metrics = {name: values for name, values in self.stats.items() if values}
        if not metrics:
            raise ValueError("No metric recorded : the run has to be played first")
        columns = 4
        rows = math.ceil(len(metrics) / columns)
        figure, axes = plt.subplots(rows, columns, figsize=(4 * columns, 2.2 * rows), sharex=True, squeeze=False,
                                    layout="constrained")
        for axis, (name, values) in zip(axes.flat, metrics.items()):
            axis.step(range(1, len(values) + 1), values, where="post", color="#257de0", linewidth=2)
            axis.set_title(f"{name} (end : {values[-1]})", loc="left", fontsize=10)
            axis.set_ylim(min(0, *values), max(1, *values) * 1.1)
            axis.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
            axis.grid(axis="y", color="#e1e0d9", linewidth=0.8)
            axis.spines[["top", "right", "left"]].set_visible(False)
            axis.tick_params(length=0, labelsize=8)
        for axis in axes.flat[len(metrics):]:
            axis.set_visible(False)
        figure.supxlabel("Moves played", fontsize=10)
        figure.suptitle(f"Run with seed {self.seed} : {self.state.end_reason or 'not finished'}, "
                        f"{len(self.state.completed_mysteries)} mysteries solved")
        if path is not None:
            figure.savefig(path, dpi=150)
        else:
            plt.show()
        plt.close(figure)

    def plot_metric(self, vars:list, path:str|None = None, ) -> None:
            vars_str = ', '.join(vars)
            values = list(map(lambda x: self.stats[x], vars))
            metrics = {vars[i]: values[i] for i in range(len(vars))}
            if not metrics:
                raise ValueError("No metric recorded : the run has to be played first")
            steps = [i for i in range (len(list(self.stats.values())[1]))]
            figure, ax = plt.subplots(figsize=(8, 4))
            for metric in vars :
                plt.plot(steps, self.stats[metric], label=metric)

            plt.xlabel("Number of in-game actions")
            plt.ylabel(f"Stat(s) of interest : {vars_str}")
            plt.legend()
            plt.title(f"Evolution of in-game stats ({vars_str}) during the game")

            if path is not None:
                figure.savefig(path, dpi=150)
            else:
                plt.show()
            plt.close(figure)

    def print_result(self) -> None:
        if self.state.end_reason is None :
            raise InvokeEndResultError("End result of the agent's run has been called but the run isn't finished.")
        print(self.state.end_reason)

if __name__ == "__main__":
    agent = Agent(13)
    agent.run()
    agent.print_result()
    agent.plot_metric(["REA", "STA", "DOOM"], "run.png")
    agent.plot_metrics("run_all_stats.png")
    print(f"Fitness : {agent.compute_fitness()}")