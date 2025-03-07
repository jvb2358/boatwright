# a collection of 'utility' functions/classes used throughout the package

def interpret_granularity(granularity:str):
    """
    :param granularity: i.e. "5-Min" or "12-DaYs"
    :return: granularity (int), granularity_unit (str)
    """

    assert "-" in granularity, "granularity must be formated as \"number-unit\""
    [num,unit] = granularity.split("-")
    num = int(num)
    unit = unit.upper()
    assert unit in ["MIN", "HOUR", "DAY"], "only MIN, HOUR, and DAY are supported"
    return num, unit
    

