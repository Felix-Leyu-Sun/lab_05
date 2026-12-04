import math
def circle_stats(radius:float):
    area = math.pi * radius**2
    circumference = 2*math.pi*radius
    return area, circumference

area,circumference = circle_stats(5)

def print_stats(area,circumference):
    print(
        f"Radius: 5\n"
        f"Area:{area:>20.2f}\n"
        f"Circumference:{circumference:>11.2f}"
    )

print_stats(area,circumference)