"""Flat icons drawn in code. Each draws inside a 200 x 200 box centred on (0, 0); `icon()` places and sizes it."""
import math

from .draw import (BLUE, GREEN, GREY, NAVY, ORANGE, PURPLE, RED, SKIN, WHITE, YELLOW, circle, fill, poly, rrect,
                   shade, stroke)

GOLD = (0.98, 0.76, 0.20)
BROWN = (0.55, 0.36, 0.24)
CREAM = (0.98, 0.95, 0.88)


def _coin(c, x=0, y=0, r=80):
    circle(c, x, y + 8, r)
    fill(c, shade(GOLD, 0.78))
    circle(c, x, y, r)
    fill(c, GOLD)
    circle(c, x, y, r * 0.72)
    fill(c, (1.0, 0.85, 0.35))
    _dollar(c, x, y, r * 0.55)


def _dollar(c, x, y, h, col=(0.80, 0.55, 0.10)):
    c.move_to(x + h * 0.45, y - h * 0.5)
    c.curve_to(x + h * 0.2, y - h * 0.75, x - h * 0.55, y - h * 0.65, x - h * 0.45, y - h * 0.25)
    c.curve_to(x - h * 0.35, y + h * 0.05, x + h * 0.45, y - h * 0.05, x + h * 0.45, y + h * 0.3)
    c.curve_to(x + h * 0.45, y + h * 0.7, x - h * 0.3, y + h * 0.75, x - h * 0.5, y + h * 0.45)
    c.move_to(x, y - h * 0.9)
    c.line_to(x, y + h * 0.9)
    stroke(c, col, h * 0.2)


def coin(c):
    _coin(c)


def cash(c):
    for k, dy in enumerate((24, 0)):
        rrect(c, -95, -55 + dy, 190, 110, 14)
        fill(c, shade(GREEN, 0.85 if k == 0 else 1.0))
    rrect(c, -80, -42, 160, 84, 10)
    fill(c, (0.55, 0.85, 0.55))
    circle(c, 0, 0, 30)
    fill(c, GREEN)
    _dollar(c, 0, 0, 22, WHITE)


def bank(c):
    poly(c, [(-100, -40), (0, -100), (100, -40)])
    fill(c, BLUE)
    c.rectangle(-90, -40, 180, 16)
    fill(c, shade(BLUE, 0.8))
    for x in (-66, -22, 22, 66):
        c.rectangle(x - 12, -20, 24, 90)
        fill(c, CREAM)
    rrect(c, -100, 72, 200, 26, 6)
    fill(c, shade(BLUE, 0.8))
    circle(c, 0, -62, 14)
    fill(c, GOLD)


def house(c):
    c.rectangle(-70, -20, 140, 110)
    fill(c, (0.98, 0.88, 0.72))
    poly(c, [(-95, -10), (0, -95), (95, -10)])
    fill(c, RED)
    rrect(c, -20, 30, 40, 60, 6)
    fill(c, BROWN)
    for x in (-55, 30):
        c.rectangle(x, 0, 26, 26)
        fill(c, (0.60, 0.82, 0.98))


def car(c):
    poly(c, [(-60, -20), (-35, -65), (40, -65), (65, -20)])
    fill(c, shade(RED, 0.9))
    for x0, x1 in ((-45, -5), (5, 50)):
        poly(c, [(x0, -24), (x0 + 10, -55), (x1 - 10, -55), (x1, -24)])
        fill(c, (0.70, 0.88, 1.0))
    rrect(c, -95, -25, 190, 60, 22)
    fill(c, RED)
    for x in (-55, 55):
        circle(c, x, 38, 24)
        fill(c, NAVY)
        circle(c, x, 38, 10)
        fill(c, GREY)


def shop(c):
    c.rectangle(-80, -20, 160, 110)
    fill(c, CREAM)
    for i in range(6):
        poly(c, [(-90 + i * 30, -60), (-60 + i * 30, -60), (-60 + i * 30, -20), (-90 + i * 30, -20)])
        fill(c, RED if i % 2 == 0 else WHITE)
        c.arc(-75 + i * 30, -20, 15, 0, math.pi)
        fill(c, RED if i % 2 == 0 else WHITE)
    rrect(c, -95, -75, 190, 20, 6)
    fill(c, shade(RED, 0.8))
    rrect(c, -60, 15, 50, 75, 4)
    fill(c, (0.60, 0.82, 0.98))
    rrect(c, 10, 15, 50, 40, 4)
    fill(c, (0.60, 0.82, 0.98))


def card(c):
    rrect(c, -95, -60, 190, 120, 16)
    fill(c, PURPLE)
    c.rectangle(-95, -35, 190, 24)
    fill(c, NAVY)
    rrect(c, -75, 5, 40, 30, 6)
    fill(c, GOLD)
    for i in range(3):
        rrect(c, -15 + i * 32, 20, 24, 10, 4)
        fill(c, WHITE, 0.8)


def phone(c):
    rrect(c, -55, -95, 110, 190, 20)
    fill(c, NAVY)
    rrect(c, -45, -75, 90, 145, 8)
    fill(c, (0.60, 0.82, 0.98))
    circle(c, 0, 82, 7)
    fill(c, GREY)
    rrect(c, -30, -50, 60, 14, 5)
    fill(c, WHITE)
    rrect(c, -30, -26, 40, 14, 5)
    fill(c, WHITE)


def _person(c, x, y, s, col):
    circle(c, x, y - 40 * s, 30 * s)
    fill(c, SKIN)
    c.move_to(x - 55 * s, y + 70 * s)
    c.curve_to(x - 55 * s, y - 15 * s, x + 55 * s, y - 15 * s, x + 55 * s, y + 70 * s)
    c.close_path()
    fill(c, col)


def person(c):
    _person(c, 0, -10, 1.3, BLUE)


def people(c):
    _person(c, -50, 5, 0.95, GREEN)
    _person(c, 50, 5, 0.95, ORANGE)
    _person(c, 0, -5, 1.1, BLUE)


def _axes(c):
    c.move_to(-85, -85)
    c.line_to(-85, 85)
    c.line_to(90, 85)
    stroke(c, NAVY, 10)


def chart_up(c):
    _axes(c)
    for i, h in enumerate((40, 70, 110, 150)):
        rrect(c, -65 + i * 40, 75 - h, 28, h, 6)
        fill(c, GREEN if i == 3 else (0.60, 0.82, 0.62))
    c.move_to(-65, 20)
    c.line_to(-15, -10)
    c.line_to(20, 5)
    c.line_to(70, -60)
    stroke(c, RED, 10)
    poly(c, [(85, -80), (50, -70), (78, -45)])
    fill(c, RED)


def chart_down(c):
    _axes(c)
    for i, h in enumerate((150, 110, 70, 40)):
        rrect(c, -65 + i * 40, 75 - h, 28, h, 6)
        fill(c, RED if i == 3 else (0.96, 0.66, 0.62))
    c.move_to(-65, -60)
    c.line_to(-15, -20)
    c.line_to(20, -35)
    c.line_to(70, 25)
    stroke(c, NAVY, 10)
    poly(c, [(85, 45), (78, 8), (52, 32)])
    fill(c, NAVY)


def clock(c):
    circle(c, 0, 0, 90)
    fill(c, BLUE)
    circle(c, 0, 0, 72)
    fill(c, WHITE)
    for k in range(12):
        a = k * math.pi / 6
        c.move_to(math.cos(a) * 58, math.sin(a) * 58)
        c.line_to(math.cos(a) * 66, math.sin(a) * 66)
    stroke(c, NAVY, 5)
    c.move_to(0, 0)
    c.line_to(0, -48)
    c.move_to(0, 0)
    c.line_to(34, 14)
    stroke(c, NAVY, 9)
    circle(c, 0, 0, 8)
    fill(c, RED)


def piggy(c):
    pink = (0.97, 0.62, 0.70)
    for x in (-45, 35):
        rrect(c, x - 12, 40, 24, 45, 8)
        fill(c, shade(pink, 0.85))
    c.save()
    c.scale(1.2, 1)
    circle(c, 0, 0, 72)
    c.restore()
    fill(c, pink)
    poly(c, [(-45, -55), (-20, -95), (-5, -60)])
    fill(c, shade(pink, 0.85))
    rrect(c, 70, -20, 30, 38, 12)
    fill(c, shade(pink, 0.85))
    circle(c, 80, -5, 4)
    circle(c, 90, -5, 4)
    fill(c, NAVY)
    circle(c, 40, -25, 7)
    fill(c, NAVY)
    rrect(c, -25, -68, 50, 10, 4)
    fill(c, NAVY)
    _coin(c, 0, -90, 22)


def gold(c):
    for x, y in ((-50, 30), (50, 30), (0, -30)):
        poly(c, [(x - 50, y + 30), (x - 35, y - 25), (x + 35, y - 25), (x + 50, y + 30)])
        fill(c, GOLD)
        poly(c, [(x - 35, y - 25), (x - 25, y - 15), (x + 25, y - 15), (x + 35, y - 25)])
        fill(c, (1.0, 0.88, 0.45))


def shield(c):
    c.move_to(0, -95)
    c.curve_to(40, -70, 70, -70, 85, -70)
    c.curve_to(85, 20, 50, 70, 0, 95)
    c.curve_to(-50, 70, -85, 20, -85, -70)
    c.curve_to(-70, -70, -40, -70, 0, -95)
    c.close_path()
    fill(c, BLUE)
    c.move_to(-35, 0)
    c.line_to(-8, 28)
    c.line_to(40, -28)
    stroke(c, WHITE, 16)


def lock(c):
    c.arc(0, -25, 48, math.pi, 0)
    c.line_to(48, 0)
    c.move_to(-48, 0)
    c.line_to(-48, -25)
    stroke(c, GREY, 18)
    rrect(c, -75, -10, 150, 105, 18)
    fill(c, GOLD)
    circle(c, 0, 30, 14)
    fill(c, NAVY)
    c.rectangle(-6, 30, 12, 30)
    fill(c, NAVY)


def question(c):
    circle(c, 0, 0, 90)
    fill(c, PURPLE)
    c.arc(0, -25, 32, math.pi * 1.05, math.pi * 2.3)
    c.line_to(0, 22)
    stroke(c, WHITE, 18)
    circle(c, 0, 55, 11)
    fill(c, WHITE)


def idea(c):
    circle(c, 0, -25, 62)
    fill(c, YELLOW)
    rrect(c, -30, 30, 60, 22, 6)
    fill(c, GREY)
    rrect(c, -24, 56, 48, 18, 6)
    fill(c, shade(GREY, 0.8))
    for k in range(7):
        a = math.pi + k * math.pi / 6
        c.move_to(math.cos(a) * 78, -25 + math.sin(a) * 78)
        c.line_to(math.cos(a) * 96, -25 + math.sin(a) * 96)
    stroke(c, YELLOW, 8)
    c.move_to(-15, 5)
    c.line_to(0, -25)
    c.line_to(15, 5)
    stroke(c, ORANGE, 6)


def globe(c):
    circle(c, 0, 0, 90)
    fill(c, BLUE)
    for pts in (((-60, -50), (-10, -70), (10, -30), (-20, 0), (-55, -10)),
                ((20, 10), (70, 0), (60, 55), (25, 60)), ((-50, 30), (-20, 40), (-30, 75))):
        poly(c, pts)
        fill(c, GREEN)
    circle(c, 0, 0, 90)
    stroke(c, shade(BLUE, 0.7), 6)


def factory(c):
    poly(c, [(-95, 90), (-95, -10), (-45, 20), (-45, -10), (5, 20), (5, -10), (55, 20), (55, 90)])
    fill(c, GREY)
    c.rectangle(55, -55, 30, 145)
    fill(c, shade(GREY, 0.8))
    for x in (-75, -25, 25):
        c.rectangle(x, 40, 26, 22)
        fill(c, YELLOW)
    for k, r in enumerate((13, 17, 21)):
        circle(c, 72 + k * 8, -64 - k * 18, r)
        fill(c, (0.85, 0.87, 0.9), 0.9)


def briefcase(c):
    rrect(c, -35, -75, 70, 40, 12)
    stroke(c, BROWN, 14)
    rrect(c, -95, -45, 190, 130, 16)
    fill(c, BROWN)
    c.rectangle(-95, 0, 190, 10)
    fill(c, shade(BROWN, 0.8))
    rrect(c, -16, -8, 32, 26, 5)
    fill(c, GOLD)


def school(c):
    poly(c, [(-100, -20), (0, -70), (100, -20), (0, 30)])
    fill(c, NAVY)
    c.move_to(-55, 0)
    c.line_to(-55, 50)
    c.curve_to(-30, 75, 30, 75, 55, 50)
    c.line_to(55, 0)
    fill(c, shade(NAVY, 1.4))
    c.move_to(75, -12)
    c.line_to(75, 60)
    stroke(c, GOLD, 7)
    circle(c, 75, 66, 12)
    fill(c, GOLD)


def heart(c):
    c.move_to(0, 85)
    c.curve_to(-120, 0, -80, -100, 0, -45)
    c.curve_to(80, -100, 120, 0, 0, 85)
    c.close_path()
    fill(c, RED)


def warning(c):
    poly(c, [(0, -90), (95, 80), (-95, 80)])
    fill(c, YELLOW)
    rrect(c, -10, -35, 20, 70, 8)
    fill(c, NAVY)
    circle(c, 0, 58, 11)
    fill(c, NAVY)


def check(c):
    circle(c, 0, 0, 90)
    fill(c, GREEN)
    c.move_to(-42, 2)
    c.line_to(-12, 34)
    c.line_to(45, -30)
    stroke(c, WHITE, 20)


def cross(c):
    circle(c, 0, 0, 90)
    fill(c, RED)
    for a, b in (((-35, -35), (35, 35)), ((35, -35), (-35, 35))):
        c.move_to(*a)
        c.line_to(*b)
    stroke(c, WHITE, 20)


def cart(c):
    c.move_to(-95, -70)
    c.line_to(-65, -70)
    c.line_to(-40, 40)
    c.line_to(70, 40)
    stroke(c, NAVY, 12)
    poly(c, [(-60, -45), (90, -45), (75, 20), (-45, 20)])
    fill(c, ORANGE)
    for x in (-25, 55):
        circle(c, x, 68, 16)
        fill(c, NAVY)


def gift(c):
    rrect(c, -80, -20, 160, 105, 8)
    fill(c, RED)
    rrect(c, -90, -50, 180, 38, 8)
    fill(c, shade(RED, 0.85))
    c.rectangle(-14, -50, 28, 135)
    fill(c, GOLD)
    for s in (-1, 1):
        c.save()
        c.translate(s * 26, -64)
        c.scale(1.4, 0.8)
        circle(c, 0, 0, 20)
        c.restore()
        stroke(c, GOLD, 9)


def plane(c):
    c.save()
    c.rotate(-0.5)
    rrect(c, -95, -16, 190, 32, 16)
    fill(c, WHITE)
    poly(c, [(-15, -10), (25, -10), (-25, -85), (-45, -85)])
    poly(c, [(-15, 10), (25, 10), (-25, 85), (-45, 85)])
    poly(c, [(-90, -5), (-65, -5), (-80, -45), (-95, -45)])
    fill(c, BLUE)
    c.restore()


def document(c):
    poly(c, [(-70, -95), (40, -95), (75, -60), (75, 95), (-70, 95)])
    fill(c, WHITE)
    poly(c, [(40, -95), (75, -60), (40, -60)])
    fill(c, GREY)
    for i, w in enumerate((100, 110, 80, 110, 60)):
        rrect(c, -50, -55 + i * 28, w, 10, 4)
        fill(c, (0.70, 0.76, 0.84))
    poly(c, [(-70, -95), (40, -95), (75, -60), (75, 95), (-70, 95)])
    stroke(c, NAVY, 6)


def calendar(c):
    rrect(c, -85, -70, 170, 160, 14)
    fill(c, WHITE)
    rrect(c, -85, -70, 170, 45, 14)
    c.rectangle(-85, -45, 170, 20)
    fill(c, RED)
    for x in (-45, 45):
        rrect(c, x - 7, -90, 14, 36, 6)
        fill(c, NAVY)
    for r in range(3):
        for k in range(4):
            rrect(c, -65 + k * 36, -10 + r * 32, 24, 20, 4)
            fill(c, BLUE if (r, k) == (1, 2) else (0.80, 0.85, 0.92))


def percent(c):
    circle(c, 0, 0, 90)
    fill(c, ORANGE)
    c.move_to(40, -45)
    c.line_to(-40, 45)
    stroke(c, WHITE, 14)
    circle(c, -32, -32, 17)
    circle(c, 32, 32, 17)
    stroke(c, WHITE, 11)


def fire(c):
    c.move_to(0, -95)
    c.curve_to(70, -30, 80, 30, 50, 70)
    c.curve_to(25, 100, -25, 100, -50, 70)
    c.curve_to(-80, 30, -55, -20, -30, -40)
    c.curve_to(-25, -10, -10, 0, 0, -95)
    c.close_path()
    fill(c, ORANGE)
    c.move_to(0, -20)
    c.curve_to(35, 15, 35, 60, 15, 78)
    c.curve_to(5, 85, -20, 85, -28, 70)
    c.curve_to(-40, 40, -15, 20, 0, -20)
    fill(c, YELLOW)


def tree(c):
    rrect(c, -14, 0, 28, 95, 8)
    fill(c, BROWN)
    for x, y, r in ((0, -40, 60), (-45, -5, 42), (45, -5, 42)):
        circle(c, x, y, r)
        fill(c, GREEN)


def star(c):
    pts = []
    for k in range(10):
        r = 95 if k % 2 == 0 else 40
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((math.cos(a) * r, math.sin(a) * r + 8))
    poly(c, pts)
    fill(c, YELLOW)


ICONS = {f.__name__: f for f in (
    coin, cash, bank, house, car, shop, card, phone, person, people, chart_up, chart_down, clock, piggy, gold,
    shield, lock, question, idea, globe, factory, briefcase, school, heart, warning, check, cross, cart, gift,
    plane, document, calendar, percent, fire, tree, star)}


def icon(c, name, x, y, size, k=1.0, rot=0.0):
    """
    Draws icon `name` centred on (x, y), `size` pixels across.

    Parameters:
    k (float): Extra scale for pop-in animation.
    rot (float): Rotation in radians (a little wobble).
    """
    if k <= 0:
        return
    c.new_path()
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    s = size / 200 * k
    c.scale(s, s)
    ICONS[name](c)
    c.restore()
