def is_positive(n):
    return "positive" if n > 0 else "non-positive"

def larger(a,b):
    return max(a,b)

def clamp(value,low,high):
    if value<low:
        return "low"
    if value >high:
        return "high"
    else:
        return value

print(is_positive(-5))
print(larger(-5,5))
print(clamp(-5,5,5))