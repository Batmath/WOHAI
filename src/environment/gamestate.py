"""
State of a run of the game (character, current mystery, locations, turn...).

For now it is only a placeholder, so that the effects and conditions (see :data:`environment.types.Effect`
and :data:`environment.types.Condition`) can already be typed with it.
"""

class GameState:
    """
    Placeholder for the state of a run of the game. Its content is still to be defined.

    Every effect and condition of the game receives the current game state as its only argument.

    At each important moment of the game (see :class:`environment.types.Trigger`), the game state will call
    :meth:`environment.status.Triggerable.react_to` on every status of the character : the game state decides
    *when* and *who*, each status decides *what*.
    """
    pass
