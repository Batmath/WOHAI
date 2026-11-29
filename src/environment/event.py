"""
Events of the game : the scenes the player goes through when investigating a location.

How it works in the game :

- When the player investigates a location (see :class:`environment.location.Location`), an event is drawn from the
  location's pool. This pool mixes generic events, that can happen in any run, and events attached to the current
  mystery (some events are also attached to a specific character or god).
- An event shows an initial text, then offers the player several choices (often more than two).
- Some choices require a skill check on one of the character's stats : the outcome then depends on the character's
  stats (success or failure). Other choices have a single, fixed outcome.
- Each outcome is a :class:`Consequence` : a text, and the changes it applies to the character (stats such as
  Reason or Stamina, items, statuses...). An outcome can also lead to a combat.

How it is represented here :

- :class:`Event` : the scene itself (its text, its choices, and what it is attached to).
- :class:`Choice` : one option offered to the player. The same class is used for the fixed actions of a location.
- :class:`Consequence` : one outcome of a choice.
"""
from environment.modifiers import Impact, StatChange
from environment.types import Condition, StatName


class Consequence:
    """
    One outcome of a :class:`Choice` : the text shown to the player, and the changes applied to the character.

    Ex : ``Consequence("You feel stronger", [StatChange(2, StatName.STR)])``.

    :param text: Text displayed when the consequence is applied.
    :type text: str

    :param impacts: Changes applied by the consequence, each following the :class:`environment.modifiers.Impact`
        interface : a :class:`environment.modifiers.StatChange` for a stat change, or an
        :class:`environment.modifiers.ObjectChange` to give or remove an object (item, ally, curse, injury, spell).
    :type impacts: list[:class:`environment.modifiers.Impact`]
    """
    # NOTE : The impacts are applied on the game state (which contains the character), not directly on the
    #        character, like every effect of the game (see environment.types.Effect) : a consequence can also
    #        change things outside the character (ex : start a combat, set a flag).
    # TODO : An outcome leading to a combat isn't represented yet (ex : a new kind of Impact).

    def __init__(self, text:str, impacts:list[Impact]) -> None:
        self.text = text
        self.impacts = impacts

    def __str__(self):
        """Returns a readable representation of the consequence : its text, then one line per impact, as given by
        :meth:`environment.modifiers.Impact.describe` (ex : ``+2 STR``, ``Gain : Knife``).

        :return: The text of the consequence and its impacts
        :rtype: str
        """
        return "{}\n Impacts:\n{}".format(self.text, "\n".join(["\t{}".format(impact.describe()) for impact in self.impacts]))


class Choice:
    """
    One option offered to the player, either during an :class:`Event` or as a fixed action available at a
    location (see :attr:`environment.location.Location.actions`).

    In the game, a choice either requires a skill check on one of the character's stats (its outcome then depends
    on success or failure), or has a single outcome. It can also cost something (ex : Doom, money), or be available
    only under some conditions (ex : action unlocked, item owned).

    Current convention for the consequences :

    - choice with a skill check : ``consequences[0]`` is the outcome on success, ``consequences[1]`` the outcome
      on failure.
    - choice without a skill check : ``consequences`` holds a single outcome.

    Ex : ``Choice("Push the door", StatName.STR, 12, [success, failure])`` or ``Choice("Leave", consequences=[leave])``.

    :param text: Text displayed for the choice.
    :type text: str

    :param skill_check: Stat checked when the choice is picked. None if there is no skill check. Defaults to None.
    :type skill_check: :class:`environment.types.StatName`, optional

    :param treshold: Treshold of the skill check. None if there is no skill check. Defaults to None.
    :type treshold: int, optional

    :param consequences: Consequences of the choice, following the convention above. Defaults to a new empty list.
    :type consequences: list[:class:`Consequence`], optional

    :param cost: What the player pays to pick the choice (ex : Doom, money). Defaults to a new empty list.
    :type cost: list[:class:`environment.modifiers.StatChange`], optional

    :param condition: Condition that has to be met for the choice to be available (ex : action unlocked, enough
        money, item owned). None if the choice is always available. Defaults to None.
    :type condition: :data:`environment.types.Condition`, optional
    """
    # TODO : The success / failure outcomes only rely on their position in ``consequences``. Explicit fields
    #        (or a list of outcomes with thresholds, for graded results) would make it clearer.
    # TODO : Nothing resolves a choice yet : the skill check rule (stat, roll...) and the payment of ``cost``
    #        are still to be implemented (ex : a ``resolve(character, rng)`` method returning the Consequence).

    def __init__(self, text:str, skill_check:StatName|None = None, treshold:int|None = None,
                 consequences:list[Consequence]|None = None, cost:list[StatChange]|None = None,
                 condition:Condition|None = None):
        self.text = text
        self.skill_check = skill_check
        self.treshold = treshold
        self.consequences = consequences if consequences is not None else [] # list of Consequence objects
        self.cost = cost if cost is not None else []
        self.condition = condition

    def is_available(self, state) -> bool:
        """Checks if the choice can currently be picked by the player.

        :param state: The current game state, given to :attr:`condition`
        :type state: :class:`environment.gamestate.GameState`

        :return: True if the choice has no condition or if its condition is met, False otherwise
        :rtype: bool
        """
        return self.condition is None or bool(self.condition(state))

    def hasRequirement(self):
        """Checks if the choice requires a skill check, i.e. if it has both a checked stat and a treshold.

        :return: True if the choice has a skill check, False otherwise
        :rtype: bool
        """
        return self.skill_check is not None and self.treshold is not None

    def __str__(self):
        """Returns a readable representation of the choice : its text, its skill check if it has one, and its
        consequences (labelled SUCCESS / FAILURE for a choice with a skill check).

        :return: The representation of the choice
        :rtype: str
        """
        if self.hasRequirement():
            res = "Requirement : {}\nOption : {}\n(Skill Check: {} >= {})\n Consequences:".format(self.hasRequirement(), self.text, self.skill_check.value, self.treshold)
            # Follows the convention of the class : index 0 is the success, any other index the failure
            for i, consequence in enumerate(self.consequences):
                res += "\n{} : {}".format("SUCCESS" if i == 0 else "FAILURE", str(consequence))
            return res
        else:
            res = self.text
            for i, consequence in enumerate(self.consequences):
                res += "\n-{}".format(str(consequence))
            return res


class Event():
    """
    A scene of the game, drawn when the player investigates a location.

    In the game, an event shows an initial text, then offers the player several choices. Events are drawn from the
    pool of the investigated location : generic events can happen in any run, while others are attached to the
    current mystery, to a specific character or to a specific god. :meth:`environment.location.Location.getAccessibleEvents`
    uses these attachments to keep only the events that can happen in the current run.

    To check if an event is attached to a character, a mystery or a god, test the matching attribute against None
    (ex : ``event.specific_mystery is not None``).

    :param id: Identifier of the event, used to check against the wikis that the event has been registered correctly.
    :type id: int

    :param initial_dialogue: Text displayed when the event starts.
    :type initial_dialogue: str

    :param choices: Choices offered to the player during the event.
    :type choices: list[:class:`Choice`]

    :param number_choices: Number of choices of the event.
    :type number_choices: int

    :param name: Name of the event.
    :type name: str

    :param specific_character: ID of the character the event is attached to. None if the event isn't
        character-specific. Defaults to None.
    :type specific_character: int, optional

    :param specific_mystery: ID of the mystery the event is attached to. None if the event isn't
        mystery-specific. Defaults to None.
    :type specific_mystery: int, optional

    :param specific_god: ID of the god the event is attached to. None if the event isn't god-specific.
        Defaults to None.
    :type specific_god: int, optional
    """
    # TODO : ``number_choices`` always equals ``len(choices)`` : it could be removed.
    # TODO : An event is only one step for now : a consequence can't lead to a follow-up text with new choices.

    def __init__(self, id, initial_dialogue, choices, number_choices, name, specific_character = None, specific_mystery = None, specific_god = None):
        self.id = id
        self.name = name
        self.initial_dialogue = initial_dialogue
        self.choices = choices
        self.number_choices = number_choices
        self.specific_character = specific_character # Some events are attached to a specific character in the game. None if the event isn't.
        self.specific_mystery = specific_mystery # Similarly, some events are attached to specific mysteries.
        self.specific_god = specific_god # Some events are also attached to certain gods.

    def getChoice(self, i):
        """Returns the choice at index ``i``.

        :param i: Index of the choice
        :type i: int

        :return: The choice at index ``i``
        :rtype: :class:`Choice`

        :raises IndexError: If ``i`` isn't a valid index of the list of choices
        """
        if i >= len(self.choices) or i < 0:
            raise IndexError("getChoice Error : tried to select an unrecognized choice on {}".format(self.name))
        return self.choices[i]

    def readChoices(self):
        """Prints the choices of the event in a readable format, numbered from 1.
        """
        # NOTE : Displaying is mixed with the model here. For the CLI and the AI agent, the display could
        #        move to a separate layer, the event only exposing its choices as data.
        for i,choice in enumerate(self.choices):
            print("Choice {}".format(i+1))
            print("{}\n".format(str(choice)))


if __name__ == "__main__":

    choice_stares_back = Choice("Stares back", StatName.STR, 12, [
        Consequence("The god is pleased with your strength", [StatChange(2, StatName.REA), StatChange(2, StatName.STA)]),
        Consequence("The god is angered by your weakness", [StatChange(-4, StatName.REA)])
    ])

    choice_runs_away = Choice("Runs away", None, None, [
        Consequence("The god respects your caution", [StatChange(1, StatName.LCK)])
    ])
    event = Event(1, "An old god has risen from its slumber. It stares at you..", [choice_stares_back, choice_runs_away], 2, "Encounter with the Old God")
    event.readChoices()
