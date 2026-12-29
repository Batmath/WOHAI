import copy
import random

from agent.agent import Agent
from environment.battle import DAMAGED_STATS, TURN_TIME
from environment.gamestate import INVESTIGATION_EXP, PERK_REROLL_DOOM, RITUAL_LENGTH
from environment.items import Weapon
from environment.location import ShopLocation
from environment.modifiers import DAMAGE, add_changes, expected_changes
from environment.moves import possible_moves, current_screen, known_check, known_impacts
from environment.passives import StatBonus
from environment.types import ActionCategory, DamageTarget, EnemyType, StatName, ThreatLevel
try:
    from gamedata.gods import GODS
except ModuleNotFoundError:
    from sample_game.gods import GODS

import torch
from torch import nn

# Stats that can be checked or changed by a move, always in this order (the same as in encode_state)
MOVE_STATS = (StatName.STR, StatName.CHA, StatName.KNW, StatName.LCK, StatName.PER, StatName.DEX)

# Each input is divided by the scale of its unit
STAT_SCALE = 12 # Scale correspond to (for normal skill check on difficulty without debuff) to the stat amount needed for 100% success in a run)
HEALTH_SCALE = 15 # STA, REA and damage
EXP_SCALE = 100 # one level for most characters
DOOM_SCALE = 10 # DOOM gained or lost
MAX_DOOM = 100
FUNDS_SCALE = 10
PERCENT = 100
BULLETS_SCALE = 5
CIGARETTES_SCALE = 14 # one pack gives 11 to 14
MYSTERIES_SCALE = 5 # max number of mysteries per run
CURSES_SCALE = 10
SPELLS_SCALE = 8
ALLIES_SCALE = 8
PERKS_SCALE = 5
INJURIES_SCALE = 8
INVENTORY_SCALE = 4 # 4 places without bonus
HEALING_SCALE = 4
ENEMIES_SCALE = 2

SAME_SCORE = 1e-6 # two scores closer than this are considered equal

# device = torch.accelerator.current_accelerator().type if torch.accelerator.is_available() else "cpu"
#print(f"Using {device} device")

#TODO :Add crossover to Neural Network class : takes one other neural network and fuse the activation layers (each activation can be from parent1 or parent2) + mutation after.

def count_inputs() -> int:
    agent = NeuralAgent(network=None, seed=1)
    agent.get_metrics_step()
    move = possible_moves(agent.state)[0]
    return len(agent.encode_state()) + len(agent.encode_move(move))

class NeuralNetwork(nn.Module):

    def __init__(self,  n_input:int, mutation_power:int=0.6):
        super().__init__()
        self.n_input = n_input
        self.mutation_power = mutation_power
        self.init_layers()

    def init_layers(self):
        self.nn_stack = nn.Sequential(
            nn.Linear(self.n_input, 128),
            nn.Tanh(),
            nn.Linear(128,128),
            nn.Tanh(),
            nn.Linear(128,1)
        )

    def forward(self, list_moves):
        output = self.nn_stack(list_moves).squeeze(-1)
        return output

    def mutate(self) -> "NeuralNetwork":
        child_network = copy.deepcopy(self)
        with torch.no_grad(): # As mentionned in the documentation no_grad is interesting when backward isn't called (no gradient calculation) -> avoid issues if gradient is used 
            for param in child_network.nn_stack.parameters():
                param += child_network.mutation_power * torch.randn_like(param)

        return child_network
    
class NeuralAgent(Agent):

    def __init__(self, network:NeuralNetwork|None = None, seed:int|None = None):
        super().__init__(seed)
        self.network = network
        self.rng = random.Random(self.seed)

    def encode_state(self):
        self.get_current_step_stats()

        # We encode where the agent is currently in the game
        in_place = int(current_screen(self.state) == "place")
        in_town = int(current_screen(self.state) == "town")
        in_city_planning = int(current_screen(self.state) == "city planning")
        in_event = int(current_screen(self.state) == "event")
        in_level_up = int(current_screen(self.state) == "level up")
        in_battle = int(current_screen(self.state) == "battle")
        in_shop = int(isinstance(self.state.location, ShopLocation))
        in_mystery_selection = int((current_screen(self.state) == "town" and self.state.mystery is None))
        
        # We also encode the current stat vs their max (in the current game)
        sta = self.current_step_stats["STA"]/self.stats["STA"][0]
        rea = self.current_step_stats["REA"]/self.stats["REA"][0]
        max_sta = self.state.character.max_stat(StatName.STA)/self.stats["STA"][0] # below 1 if an injury lowered it
        max_rea = self.state.character.max_stat(StatName.REA)/self.stats["REA"][0]
        strength = self.current_step_stats["STR"]/STAT_SCALE
        cha = self.current_step_stats["CHA"]/STAT_SCALE
        knw = self.current_step_stats["KNW"]/STAT_SCALE
        lck = self.current_step_stats["LCK"]/STAT_SCALE
        per = self.current_step_stats["PER"]/STAT_SCALE
        dex = self.current_step_stats["DEX"]/STAT_SCALE

        exp = self.current_step_stats["EXP"]/EXP_SCALE # total gained in the run, levels included
        can_level_up = int(self.state.character.can_level_up())
        doom = self.current_step_stats["DOOM"]/MAX_DOOM
        funds = self.current_step_stats["FUNDS"]/FUNDS_SCALE
        bullets = self.state.character.bullets/BULLETS_SCALE
        cigarettes = self.state.character.cigarettes/CIGARETTES_SCALE

        n_items = self.current_step_stats["NB_ITEMS"]/(3 + self.state.character.inventory_size) #(3 items equipped + items in inventory
        n_solved_mysteries = self.current_step_stats["NB_MYSTERIES_SOLVED"]/MYSTERIES_SCALE
        n_steps_current_mystery = self.state.mystery.step_index / len(self.state.mystery.route) if self.state.mystery is not None else 0
        n_curses = self.current_step_stats["NB_CURSES"]/CURSES_SCALE
        n_spells = self.current_step_stats["NB_SPELLS"]/SPELLS_SCALE
        n_allies = self.current_step_stats["NB_ALLIES"]/ALLIES_SCALE
        n_perks = self.current_step_stats["NB_PERK"]/PERKS_SCALE
        n_injuries = self.current_step_stats["NB_INJURIES"]/INJURIES_SCALE

        free_inventory_place = (self.state.character.inventory_size - len(self.state.character.inventory))/INVENTORY_SCALE
        slot_a_free = int(self.state.character.is_empty_slot("A"))
        slot_b_free = int(self.state.character.is_empty_slot("B"))
        slot_c_free = int(self.state.character.is_empty_slot("C"))

        # Average melee damage per turn of the best weapon carried : damage * chance to hit * attacks per turn (0 without a weapon)
        weapons = [item for item in self.state.character.equipped_items() + self.state.character.inventory if isinstance(item, Weapon)]
        best_weapon_dmg = max((weapon.melee_damage * weapon.hit_chance/PERCENT * (TURN_TIME // weapon.speed) for weapon in weapons), default=0)/HEALTH_SCALE

        n_healing = 0 # items restoring STA or REA
        for item in self.state.character.inventory:
            changes = item.expected_changes(self.state)
            if changes.get("STA", 0) > 0 or changes.get("REA", 0) > 0:
                n_healing += 1/HEALING_SCALE

        # Places chosen in city planning : 1 if the place is open, 0 if it's closed (always in the same order)
        open_places = [int(place in self.state.active_sub_locations(location))
                       for location in self.state.planned_locations() for place in location.sub_locations]


        # Old God of the run : one 0/1 per god
        old_god = [int(self.state.god is not None and self.state.god.name == god.name) for god in GODS]

        battle = self.state.battle
        n_ennemies = len(battle.living_enemies)/ENEMIES_SCALE if in_battle else 0
        enemy_pwr = battle.target.power/PERCENT if in_battle else 0 # subtracted from the chance to hit
        enemy_health = battle.target.health/HEALTH_SCALE if in_battle else 0 # same scale as the damage
        enemy_type = [int(in_battle and battle.target.enemy_type is type_checked) for type_checked in EnemyType] # one 0/1 per type

        # Normal attack of the enemy attacking this turn : its damage goes in what it targets, the others are at 0
        attack = battle.attacker.normal_attack if in_battle and battle.attacker is not None else None
        # What it really changes, with what the character has (ex : 1 more damage with a burn)
        enemy_changes = {"STA": 0, "REA": 0, "DOOM": 0}
        if attack is not None:
            for stat in DAMAGED_STATS[attack.target]:
                change = attack.damage if stat is StatName.DOOM else -attack.damage
                add_changes(enemy_changes, self.state.expected_stat_change(stat, change, "combat"))
        hits_all = attack is not None and attack.target is DamageTarget.ALL # STA and REA
        enemy_damage_rea = -enemy_changes["REA"]/HEALTH_SCALE if not hits_all else 0
        enemy_damage_sta = -enemy_changes["STA"]/HEALTH_SCALE if not hits_all else 0
        enemy_damage_doom = enemy_changes["DOOM"]/DOOM_SCALE
        enemy_damage_all = -enemy_changes["REA"]/HEALTH_SCALE if hits_all else 0
        special_announced = int(attack is not None and battle.attacker.next_attack is not None and battle.attacker.next_attack.special)
        speed_left = battle.time_left(self.state)/TURN_TIME if in_battle else 0
        queue = [action for action in battle.queue if action.condition_met(self.state)] if in_battle else []
        n_queued_speed_offensive = sum(action.time_needed(self.state) for action in queue if action.category is ActionCategory.OFFENSIVE)/TURN_TIME
        n_queued_speed_defensive = sum(action.time_needed(self.state) for action in queue if action.category is ActionCategory.DEFENSIVE)/TURN_TIME
        n_queued_speed_support = sum(action.time_needed(self.state) for action in queue if action.category is ActionCategory.SUPPORT)/TURN_TIME
        n_queued_speed_spiritual = sum(action.time_needed(self.state) for action in queue if action.category is ActionCategory.SPIRITUAL)/TURN_TIME
        # Bonus of the next attack once the queue is played : an attack of the queue uses it up
        hit_bonus = battle.hit_bonus if in_battle else 0
        for action in queue:
            hit_bonus = 0 if action.is_attack else hit_bonus + action.expected_changes(self.state).get("hit bonus", 0)
        hit_bonus /= PERCENT

        # Steps of the ritual given to the player : 1 for the first choice (Clap), -1 for the second one (Bow), 0 if not known yet
        known_steps = []
        for step in self.state.known_ritual:
            if step == "Clap":
                known_steps.append(1)
            else:
                known_steps.append(-1)
        ritual_step_1, ritual_step_2, ritual_step_3, ritual_step_4, ritual_step_5 = known_steps + [0] * (RITUAL_LENGTH - len(known_steps))
        # Steps of the ritual already queued this turn : the next one to do is the one after
        n_ritual_steps_queued = sum(action.name in self.state.ritual_choices for action in queue)/RITUAL_LENGTH
        # Number of right steps in the last try of this fight, -1 if none was tried
        n_ritual_steps_correct = battle.last_ritual_score/RITUAL_LENGTH if in_battle and battle.last_ritual_score is not None else -1

        return [in_place, in_town, in_city_planning, in_event, in_level_up, in_battle, in_shop, in_mystery_selection,
                sta, rea, max_sta, max_rea, strength, cha, knw, lck, per, dex,
                exp, can_level_up, doom, funds, bullets, cigarettes,
                n_items, n_solved_mysteries, n_steps_current_mystery, n_curses, n_spells, n_allies, n_perks, n_injuries,
                free_inventory_place, slot_a_free, slot_b_free, slot_c_free, best_weapon_dmg, n_healing,
                *open_places, *old_god,
                n_ennemies, enemy_pwr, enemy_health, *enemy_type,
                enemy_damage_rea, enemy_damage_sta, enemy_damage_doom, enemy_damage_all, special_announced,
                speed_left, n_queued_speed_offensive, n_queued_speed_defensive, n_queued_speed_support, n_queued_speed_spiritual,
                hit_bonus, ritual_step_1, ritual_step_2, ritual_step_3, ritual_step_4, ritual_step_5, n_ritual_steps_queued, n_ritual_steps_correct]

    def encode_move(self, move):
        kind, subject = move.kind, move.subject

        # What sort of move it is
        queue_action = int(kind == "queue")
        use_item = int(kind == "use")
        go_somewhere = int(kind in ("go to", "investigate"))
        discard = int(kind == "discard")
        sell = int(kind == "sell")
        cast_spell = int(kind == "cast")
        buy = int(kind in ("buy", "buy discount"))
        play_turn = int(kind == "play turn")
        take_back = int(kind == "take back")

        changes = {}
        hit_chance = 0
        time = 0
        passives = [] # permanent effects of what is gained (a perk, an item)
        lost_passives = [] # those of the item replaced
        stat_checked = None
        is_mystery_place = 0
        place_threat = 0

        if kind == "queue":
            changes = subject.expected_changes(self.state)
            time = subject.time_needed(self.state)
            if subject.is_attack:
                hit_chance = self.state.battle.hit_chance(self.state, subject, with_bonus=False) # the bonus is in encode_state
        elif kind in ("use", "cast"):
            changes = subject.expected_changes(self.state)
        elif kind == "throw":
            changes = {DAMAGE: self.state.thrown_damage(subject)}
        elif kind == "buy": # what the item does once used, equipped or carried, and its price
            changes = subject.expected_changes(self.state)
            changes["FND"] = -next(price for item, price in self.state.location.visible_offer(self.state) if item is subject)
            passives = subject.passives
            if isinstance(subject, Weapon):
                changes[DAMAGE] = subject.melee_damage
                hit_chance = subject.hit_chance
                time = subject.speed
        elif kind == "buy discount": # only the price is known, not the item
            shop = self.state.location
            changes = {"FND": -max(self.state.price(item, shop.discount_price, "buy") for item in shop.discount_items)}
        elif kind == "equip": # what it changes, compared to the item it replaces
            changes = expected_changes(subject.worn_impacts, self.state)
            passives = subject.passives
            replaced = self.state.character.slots[subject.slot]
            if replaced is not None:
                add_changes(changes, expected_changes([impact.opposite() for impact in replaced.worn_impacts], self.state))
                lost_passives = replaced.passives
            if isinstance(subject, Weapon):
                changes[DAMAGE] = subject.melee_damage
                hit_chance = subject.hit_chance
                time = subject.speed
        elif kind == "sell":
            changes = {"FND": subject.sell_price}
        elif kind == "level up":
            perk, stat = subject
            changes = {stat.value: self.state.level_up_gains[stat]}
            if perk is not None:
                add_changes(changes, expected_changes(perk.gain_impacts, self.state))
                passives = perk.passives
        elif kind == "reroll":
            if self.state.offered_perks is not None:
                changes = {"DOOM": PERK_REROLL_DOOM}
            elif subject is not None: # a shop, the mysteries are free
                changes = {"DOOM": subject.reroll_doom}
        elif kind in ("choice", "action"):
            changes = expected_changes(known_impacts(subject), self.state)
            stat_checked = known_check(subject, self.state) # None if there is no check, or if the player doesn't know it
        elif kind in ("go to", "investigate"):
            changes = expected_changes(subject.visit_cost, self.state)
            if kind == "investigate":
                changes["DOOM"] = changes.get("DOOM", 0) + self.state.investigation_doom(subject)
                changes["EXP"] = changes.get("EXP", 0) + INVESTIGATION_EXP
                # All the places where the step can be : when it has to be searched, the player doesn't know which one is right
                is_mystery_place = int(subject in self.state.mystery.current_step.candidates)
                place_threat = self.state.threat(subject)/ThreatLevel.DOOMED # 0 (safe) up to 1 (doomed)

        # What isn't an attack and isn't a weapon always hits (ex : throwing or casting...)
        damage = changes.get(DAMAGE, 0)
        if damage > 0 and hit_chance == 0 and not (kind == "queue" and subject.is_attack):
            hit_chance = 100

        enemy_miss_chance = changes.get("enemy miss chance", 0)/PERCENT # this turn (ex : Dodge)
        enemy_power_change = changes.get("enemy power", 0)/PERCENT # until the end of the fight (ex : the flash of the camera)
        next_hit_bonus = changes.get("hit bonus", 0)/PERCENT # for the next attack (ex : Boost hit)
        reduces_damage = int(changes.get("damage taken", 0) < 0) # this turn (ex : Brace)

        # Step of the ritual : 1 for Clap, -1 for Bow (the same as in encode_state), 0 for any other move
        ritual_step = 0
        if kind == "queue" and subject.name == "Clap":
            ritual_step = 1
        elif kind == "queue" and subject.name == "Bow":
            ritual_step = -1

        # Points gained or lost for each stat (0 if it doesn't change), then 1 for the stat checked by the choice
        stat_changes = []
        stats_checked = []
        for stat in MOVE_STATS:
            change = changes.get(stat.value, 0)
            for bonus in passives:
                if isinstance(bonus, StatBonus) and bonus.stat is stat and bonus.counts(self.state.character):
                    change += bonus.amount
            for bonus in lost_passives:
                if isinstance(bonus, StatBonus) and bonus.stat is stat and bonus.counts(self.state.character):
                    change -= bonus.amount
            stat_changes.append(change)
            stats_checked.append(int(stat is stat_checked))

        # A negative restored indicates a cost (stored under the same value)
        sta_restored = changes.get("STA", 0)/HEALTH_SCALE
        rea_restored = changes.get("REA", 0)/HEALTH_SCALE
        doom_restored = -changes.get("DOOM", 0)/DOOM_SCALE
        funds_gain = changes.get("FND", 0)/FUNDS_SCALE
        exp_gain = changes.get("EXP", 0)/EXP_SCALE

        return [queue_action, use_item, go_somewhere, discard, sell, cast_spell, buy, play_turn, take_back,
                is_mystery_place, place_threat,
                damage/HEALTH_SCALE, hit_chance/PERCENT, time/TURN_TIME,
                sta_restored, rea_restored, doom_restored, funds_gain, exp_gain,
                enemy_miss_chance, enemy_power_change, next_hit_bonus, reduces_damage, ritual_step,
                *stat_changes, *stats_checked]

    def select_move(self, state):
        state_encoded = self.encode_state()
        moves = possible_moves(state)
        moves_encoded = torch.Tensor([state_encoded + self.encode_move(move) for move in moves])
        scores = self.network(moves_encoded)
        confidence_scores = torch.softmax(scores, dim=-1).tolist()
        highest_confidence_score = max(confidence_scores)
        # Several moves can have the highest score, in that case, one of them is picked at random.
        # Not compared with == as the same encoding can give scores that differ by a rounding error
        best_moves = []
        for move, score in zip(moves, confidence_scores):
            if highest_confidence_score - score < SAME_SCORE:
                best_moves.append(move)
        selected_move = self.rng.choice(best_moves)
        self.log += f"Neural Agent selected Move : {selected_move.text} with confidence {highest_confidence_score}\n"
        return selected_move

if __name__ == "__main__":
    print()
