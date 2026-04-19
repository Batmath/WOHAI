from . import event
import random

class Location():

    def __init__(self, events = [], ennemies = []):
        self.events = events
        self.ennemies = ennemies
        self.accessibleEvents = []
        
    def getEvents(self):
        """
        Accessor that return the list of events that are attached to a specific location
                
        Input : 
            -
        Output : 
            self.events
        """
        return self.events
    
    def getEnnemies(self):
        """
        Accessor that return the list of ennemies that are attached to a specific location
                
        Input : 
            -
        Output : 
            self.ennemies
        """
        return self.ennemies

    def resetAccessibleEvents(self):
        """
        Reset the list of accessible events at a given time (useful for when changing mysteries as there will be mystery-specific events)
                
        Input : 
            -
        Output : 
            -
        """
        self.events = []

    def getAccessibleEvents(self, mystery, character):
        self.resetAccessibleEvents()
        """
        Given the current character and mystery, give the list of accessible events (non specifc events and specific event for a given mystery and a given character).

        Input : 
            mystery 
            character
        Output : 
            -
        """
        res = []
        for event in self.events:
            if ((not event.isMysterySpecific() and not event.isSpecific()) or (event.isMysterySpecific() and event.specific_mystery == mystery.id) or (event.isSpecific() and event.specific_character == character.id)):
                res.append(event)
        self.accessibleEvents = res

class SpecialLocation(Location):
    def __init__(self, choices):
        super().__init__()
        self.choices = choices
    
    def getChoices(self):
        """
        Method that return the list of consequences for each choice available to a user

        Input : -
        Output : self.choices
        """
        return self.choices
    
    def getChoice(self, i):
        """
        Method that return the consequences of the choice at index i

        Input :
            i : index of the choice selected
        Output : 
            self.choices[i] : the consequences of the choice at index i
        """
        if i > len(self.choices):
            raise IndexError("Le choix sélectionné n'existe pas")
        else:
            return self.choices[i]
    
class ShopLocation(Location):

    def __init___(self, availableItems, seed, discountItems):
        super().__init__()
        self.availableItems = availableItems
        self.purchasableItems = self.pickItems()
        self.seed = seed
        self.discountItems = discountItems
        
    def pickItems(self, n, yakuzaCard = False, discount = False):
        """
        Method that returns a list of items taking into account the presence of discount items or not, as well as the possession of a Yakuza Card (Perk that can be obtained for a player)

        Input :
            n : Number of items to pick
            yakuzaCard : Boolean indicating whether the player has the Yakuza Card or not
            discount : Boolean indicating whether there are discount items or not
        Output :
            A random list of items 
        """
        random.seed(self.seed)
        discount_item = []
        if discount:
            discount_item = random.choices(self.discountItems, k = 1)
            discount_item[0].setPrice(1)
        if yakuzaCard:
            return(random.choices(self.availableItems, k = n+1))
        else:
            return(random.choices(self.availableItems, k = n+1))
    
    def getPurchasableItems(self):
        """
        Method that returns the list of purchasable item

        Input : -
        Output : The list of purchasable items
        """
        return self.purchasableItems
    

if __name__ == '__main__':
    main()
    


