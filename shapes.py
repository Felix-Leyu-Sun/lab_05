import math
def circle_area(radius):
    """calculate the area of a circle"""
    area = math.pi * (radius ** 2)
    return area

def circle_circumference(radius):
    """calculate the circumference of a circle"""
    area = math.pi * radius * 2
    return area

def rectangle_area(w,h):
    """calculate the area of a rectangle"""
    area = w * h

def rectangle_perimeter(w,h):
    """calculate the perimeter of a rectangle"""
    area = w*h
    return area

def triangle_area(base, height):
    return 0.5 * base * height