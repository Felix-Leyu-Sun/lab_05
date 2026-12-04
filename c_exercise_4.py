def shipping_cost(weight):
    if weight <= 1:
        return 3.00
    if weight <= 5:
        return 5.50
    if weight <= 20:
        return 9.00
    return 15.00

def print_quote():
    print(f"{"Weight":<15}{"Cost":^10}")
    print("-"*25)
    print(f"{"Up to 1 kg":<15}{"€3.00":^10}")
    print("-"*25)
    print(f"{"1kg-5kg":<15}{"€5.50":^10}")
    print("-"*25)
    print(f"{"5kg-20kg":<15}{"€9.00":^10}")
    print("-"*25)
    print(f"{"Over 20 kg":<15}{"€15.00":^10}")

print(shipping_cost(0.5))
print_quote()

