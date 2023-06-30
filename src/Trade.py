import datetime as dt

class Trade():
    def __init__(self, buy_date, sell_date, buy_price, sell_price):
        self.buy_date = buy_date
        self.sell_date = sell_date
        self.buy_price = buy_price
        self.sell_price = sell_price
    
    def print_trade(self):
        b = dt.datetime.fromtimestamp(self.buy_date)
        s = dt.datetime.fromtimestamp(self.sell_date)
        # mdates.DateFormatter('%Y-%m-%d, %H:%M')
        dates_string = "dates: "+str(b)+" to "+str(s)
        prices_string = ", prices: buy="+str(self.buy_price)+" sell="+str(self.sell_price)
        print(dates_string+prices_string)
    
    def profit(self):
        return self.sell_price - self.buy_price
    
    def percent_profit(self):
        return 100*self.profit()/self.buy_price
    
    def length_of_trade(self):
        d_buy = dt.datetime.fromtimestamp(self.buy_date)
        d_sell = dt.datetime.fromtimestamp(self.sell_date)
        trade_length = d_sell - d_buy
        trade_length = int(round(trade_length.total_seconds() / 60))
        return trade_length
        
    def trades_obj(self):
        trades_obj = {
            'buy_date': self.buy_date,
            'sell_date': self.sell_date,
            'buy_price': self.buy_price,
            'sell_price': self.sell_price
        }
        return trades_obj