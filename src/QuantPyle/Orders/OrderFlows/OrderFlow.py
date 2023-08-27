from abc import ABC, abstractmethod

class OrderFlow(ABC):
    """
    Order flows facilitate the generation and management of orders in a generalized class.
    The intended use is to empower strategies to generate 'complex' buy and sell sequences, producing many orders

    but the weird thing, is that there really isnt anything generalizable about them???
    """

    def __init__(self):
        pass

    @abstractmethod
    def step(self):
        """
        any actions that need to happen
        """
        pass

