def line_total(qty, unit_price, discount=0.0):
    return qty * unit_price *(1-discount)

def apply_vat(amount, rate=0.23):
    return amount * (1+rate)

def format_money(amount):
    pass