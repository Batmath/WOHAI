import math
import random
from itertools import count
from pathlib import Path

from agent.network import NeuralNetwork, NeuralAgent, count_inputs
from concurrent.futures import ProcessPoolExecutor

import torch
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

torch.set_num_threads(1)

class Population():

    def __init__(self, n_games, seed, network, id, parent_id=None, family=None):
        self.agents = []
        self.network = network
        self.seed = seed
        self.n_games = n_games
        self.rng = random.Random(seed)
        self.id = id
        self.parent_id = parent_id
        self.family = family if family is not None else id
        self.runs = [] # what play returned for each game of the current generation

    def average_fitness(self):
        if self.runs == []:
            raise Exception("The runs weren't computed, start them before calling to get the fitnesses")
        fitnesses = list(map(lambda x : x["fitness"], self.runs))
        return sum(fitnesses)/len(fitnesses)

    @staticmethod
    def play(network, seed):
        agent = NeuralAgent(network, seed)
        agent.run(verbose=True) # verbose writes each turn in agent.log
        return {"seed": seed, "fitness": agent.compute_fitness(), "end_reason": agent.state.end_reason, "log": agent.log, "stats": agent.stats}

    def run_games(self, network, seeds=None, workers=4):
        if seeds is None: # the population is used alone, without a PopulationPool giving the same seeds to all of them
            seeds = [self.rng.randrange(10**9) for _ in range(self.n_games)]
        with ProcessPoolExecutor(workers) as pool:
            self.runs = list(pool.map(self.play, [network] * self.n_games, seeds))


    def save_logs(self, path):
        """Writes in the folder the log of each game (run_<seed>.txt), and the metrics of all of them (metrics.png)."""
        folder = Path(path)
        folder.mkdir(parents=True, exist_ok=True)
        for run in self.runs:
            header = f"Population {self.id} (parent : {self.parent_id}, family : {self.family})\n"
            header += f"Seed : {run['seed']}, end : {run['end_reason']}, fitness : {run['fitness']:.1f}\n\n"
            (folder / f"run_{run['seed']}.txt").write_text(header + run["log"], encoding="utf-8")
        self.plot_runs(folder / "metrics.png")

    def plot_runs(self, path):
        """One graph per metric, with one line per game. The game with the best fitness is in blue, the others in grey."""
        if not self.runs:
            raise ValueError("No game recorded : run_games has to be called first")
        runs = sorted(self.runs, key=lambda run: run["fitness"]) # the best one is drawn last, above the others
        metrics = list(runs[0]["stats"])
        columns = 4
        rows = math.ceil(len(metrics) / columns)
        figure, axes = plt.subplots(rows, columns, figsize=(4 * columns, 2.2 * rows), sharex=True, squeeze=False, layout="constrained")
        for axis, metric in zip(axes.flat, metrics):
            for run in runs:
                values = run["stats"][metric]
                is_best = run is runs[-1]
                color = "#257de0" if is_best else "#a3a29b"
                axis.step(range(len(values)), values, where="post", color=color, linewidth=2 if is_best else 1,
                          label=f"best game (seed {run['seed']})" if is_best else None)
                axis.plot(len(values) - 1, values[-1], "o", color=color, markersize=4) # end of the game
            axis.set_title(metric, loc="left", fontsize=10)
            lowest = min(min(run["stats"][metric]) for run in runs)
            highest = max(max(run["stats"][metric]) for run in runs)
            axis.set_ylim(min(0, lowest * 1.1), max(1, highest) * 1.1)
            axis.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
            axis.grid(axis="y", color="#e1e0d9", linewidth=0.8)
            axis.spines[["top", "right", "left"]].set_visible(False)
            axis.tick_params(length=0, labelsize=8)
        for axis in axes.flat[len(metrics):]:
            axis.set_visible(False)
        average = sum(run["fitness"] for run in runs) / len(runs)
        figure.supxlabel("Moves played", fontsize=10)
        figure.suptitle(f"Population {self.id} (family {self.family}) : {len(runs)} games, average fitness {average:.1f}, best {runs[-1]['fitness']:.1f}")
        figure.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper right", frameon=False)
        figure.savefig(path, dpi=100)
        plt.close(figure)


class PopulationPool():

    def __init__(self, n_generation, n_populations, n_games, seed, top:int=0.1):
        self.n_generation = n_generation
        self.seed = seed
        self.n_populations = n_populations
        self.n_games = n_games
        n_inputs = count_inputs()
        self.rng_picker = random.Random(self.seed)
        self.log_dir = "./logs/"
        self.top = top
        self.ids = count()
        
        torch.manual_seed(self.seed)
        self.populations = [Population(self.n_games, self.seed, NeuralNetwork(n_inputs), id=next(self.ids), parent_id=None, family=None) for i in range(self.n_populations)]

    def make_child(self, parent):
        return Population(self.n_games, self.seed, parent.network.mutate(), id=next(self.ids), parent_id=parent.id, family=parent.family)

    def game_seeds(self, generation: int) -> list[int]:
        rng = random.Random(f"{self.seed}-{generation}")
        return [rng.randrange(10**9) for _ in range(self.n_games)]

    def run_generation(self, generation):
        fitnesses = []
        seeds = self.game_seeds(generation) # the same games for every population, new ones at each generation
        for population in self.populations:
            population.run_games(population.network, seeds)
            fitnesses.append(population.average_fitness())
        pop_fitnesses = sorted(zip(self.populations, fitnesses), key=lambda x: x[1], reverse=True)
        return pop_fitnesses

    def run(self, full_log=False):
        for i in range(self.n_generation):
            new_pop = []
            fitness_pops = self.run_generation(i)
            top_n = self.n_populations/(1/self.top)
            if not top_n.is_integer():
                top_n = np.floor(top_n)
            top_n = int(top_n)
            n_repop = self.n_populations - top_n
            n_mutation,leftover_mutation = n_repop//top_n, n_repop%top_n

            if full_log:
                for pop, fitness in fitness_pops:
                    pop.save_logs(self.log_dir + f"seed{self.seed}/G{i:03d}/P{pop.id:04d}")

            top_ten_pop = fitness_pops[:top_n]
            for pop, fitness in top_ten_pop:
                if not full_log:
                    pop.save_logs(self.log_dir + f"seed{self.seed}/G{i:03d}/P{pop.id:04d}")
                new_pop.append(pop)
                new_pop += [self.make_child(pop) for _ in range(n_mutation)]

            pops = self.rng_picker.choices(top_ten_pop, k=leftover_mutation)
            new_pop += [self.make_child(pop) for pop in pops]
            self.populations = new_pop

if __name__ == "__main__":
    experiment = PopulationPool(n_generation=50, n_populations=10, n_games=20, seed=5, top=0.25)
    experiment.run(full_log=False)
