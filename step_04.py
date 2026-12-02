def divide(a,b):
    if b == 0:
        return None
    else:
        return a / b

result = divide(10,0)

if result == None:
    print("We can't divide by ZERO")
else :
    print(f"Result = {result}")
