class Enemy():
    type : list
    health : int
    damage : int
    targetDmg : str
    power : int
    xp : int
    weakness : list
    
    def __init__(self, type, damage, targetDmg, power, xp, weakness, actions, skill = None):
        self.type = type
        self.damage = damage
        self.targetDmg = targetDmg
        self.power = power
        self.xp = xp
        self.weakness = weakness
        self.skill = skill
        self.actions = actions
    
    def getType(self):
        return self.type
    
    def getDamage(self):
        return self.damage
    
    def getTargetDMG(self):
        return self.targetDmg
    
    def getPower(self):
        return self.power
    
    def getWeakness(self):
        return self.weakness
    
    def getActions(self):
        return self.actions

    def getSkill(self):
        return self.skill 

if __name__ == '__main__':
    main()
