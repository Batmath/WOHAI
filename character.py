"""
Class representing a character in a game of world of Horror
A character is initialized thanks to :
characteristics : an array of format [STR,DEX,PER,KNW,CHR]
"""
class Character():
    _STR : int
    _DEX : int
    _PER : int
    _KNW : int
    _CHR : int
    _spells : list
    _level : int
    _exp : int
    _inventory : list # This list has to be define as a list of objects.
    _slotA : int #Has to be defined as an instance of the class Object
    _slotB : int # Has to be defined as an instance of the class Object
    _slotC : int #Has to be defined as an instance of the class Object
    _STA : int
    _REA : int

    """
    Constructor for the Character class

    Input
    ====================================================================================
    stats : an array of format [STR,DEX,PER,KNW,CHR]

    Output
    ====================================================================================
    Nothing.
    """

    def __init__(self,stats, spells):
        self.init_stats(stats)
        self._spells = spells

    """
    Method that initialize the players statistics according to what is given as an input

    Input
    ====================================================================================
    characteristics : an array of format [STR,DEX,PER,KNW,CHR]
    spells : a list of spells ID's

    Output
    ====================================================================================
    Nothing.
    """

    def init_stats(self, characteristics):
        self._STR, self._DEX, self._PER, self._KNW, self._CHR = characteristics
    
    # Setters for each of the character statistics
    # Setter for the character's strength
    def setStr(self, str):
        self._STR = str

    # Setter for the character's dexterity
    def setDex(self, dex):
        self._DEX = dex
    
    # Setter for the character's perception
    def setPer(self, per):
        self._PER = per
    
    # Setter for the character's knwoledge
    def setKnw(self, knw):
        self._KNW = knw
    
    # Setter for the character's charisma
    def setChr(self, chr):
        self._CHR = chr
    
    def setLvl(self, lvl):
        self._LVL = lvl

    def setExp(self, exp):
        self._EXP = chr

    def setSta(self, sta):
        self._STA = chr

    def setRea(self, rea):
        self._REASON = rea
    
    # Accessor for each of the character statistics
    # Accessor for the character's strength
    def str(self, str):
        return self._STR

    # Accessor for the character's dexterity
    def dex(self, dex):
        return self._DEX
    
    # Accessor for the character's perception
    def per(self, per):
        return self._PER
    
    # Accessor for the character's knwoledge
    def knw(self, knw):
        return self._KNW
    
    # Accessor for the character's charisma
    def chr(self, chr):
        return self._CHR
    
    def lvl(self, lvl):
        return self._LVL

    def exp(self, exp):
        return self._EXP

    def sta(self, sta):
        return self._STA

    def rea(self, rea):
        return self._REA
    
    # method that return all of the character's stats
    def stats(self):
        return [self._STR, self._DEX, self._PER, self._KNW, self._CHR]



if __name__ == "__main__" :
    Test = Character([0,1,0,1,0], [])
    print(Test.stats())
    Test.setChr(5)
    Test.setStr(14)
    print(Test.stats())