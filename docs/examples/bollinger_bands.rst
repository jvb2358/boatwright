Bollinger Bands Example
=======================

The Bollinger Bands indicator gives the standard deviation of the price movement over a given window.
A common strategy is to buy when the price crosses below the lower band, and sell when the price crosses above the upper band.
This strategy also uses trailing orders, which places the desired order one a certain price movement is observed.
Here, the buys are only executed when the price increases 1% with respect to the minimum price (since order placement), and the sells are only executed when the price decreases 1% with respect to the maximum price (since order placement).
Finally, instead of buying/selling the entire position, this strategy only buys/sells 50% of the position at a time.
Committing a fraction of your position is another way to mitigate risk of and avoid being trapped by short term price swings.


**Python source code:** :download:`../../examples/bollinger_bands.py`

.. literalinclude:: ../../examples/bollinger_bands.py

.. image:: images/bollinger/price.png
    :align: center

.. image:: images/bollinger/triggers.png
    :align: center

.. image:: images/bollinger/assets.png
    :align: center

.. image:: images/bollinger/aum.png
    :align: center

