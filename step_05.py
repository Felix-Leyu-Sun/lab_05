from typing import cast


def calculate_area(width, height):
       """Calculate and return the area of a rectangle

                   Args:
                       width: The width of the rectangle (number).
                       height: The height of the rectangle (number)

            Returns:
                  The area as a number (width * height)
       """
       return width * height

def calculate_perimeter(width, height):
    return 2* (width + height)

print(calculate_area(5,3))
print(calculate_perimeter(5,3))

help(calculate_area)