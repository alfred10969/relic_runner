"""Shared UI helpers: text, stars, buttons and keyboard/mouse menus. (Dev 2)"""
import math

import pygame

import audio
from config import COLORS


def draw_text(surface, font, text, color, center=None, topleft=None, midleft=None):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    elif midleft:
        rect.midleft = midleft
    surface.blit(img, rect)
    return rect


def wrap_text(font, text, max_width):
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if font.size(test)[0] <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_star(surface, center, radius, filled=True):
    cx, cy = center
    pts = []
    for i in range(10):
        r = radius if i % 2 == 0 else radius * 0.45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    if filled:
        pygame.draw.polygon(surface, COLORS["star"], pts)
    else:
        pygame.draw.polygon(surface, COLORS["star_empty"], pts, 2)


def dim(surface, alpha=150):
    shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    surface.blit(shade, (0, 0))


class Button:
    def __init__(self, label, on_click, enabled=True, stars=None):
        self.label = label
        self.on_click = on_click
        self.enabled = enabled
        self.stars = stars          # None = no stars shown, 0-3 = show that many
        self.rect = pygame.Rect(0, 0, 0, 0)


class ButtonList:
    """A vertical menu. Mouse: hover and click. Keyboard: up/down, Enter or Space."""

    def __init__(self, app, buttons, center_x, top, width=380, height=44, gap=12):
        self.app = app
        self.buttons = buttons
        for i, b in enumerate(buttons):
            b.rect = pygame.Rect(center_x - width // 2, top + i * (height + gap), width, height)
        self.selected = next((i for i, b in enumerate(buttons) if b.enabled), 0)

    def _step(self, d):
        n = len(self.buttons)
        for _ in range(n):
            self.selected = (self.selected + d) % n
            if self.buttons[self.selected].enabled:
                return

    def _activate(self, i):
        b = self.buttons[i]
        if b.enabled:
            audio.play_sfx("click")
            b.on_click()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self._step(-1)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._step(1)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self._activate(self.selected)
        elif event.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.enabled and b.rect.collidepoint(event.pos):
                    self.selected = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(event.pos):
                    self._activate(i)
                    break

    def draw(self, surface):
        font = self.app.font(28)
        for i, b in enumerate(self.buttons):
            if not b.enabled:
                color, text_color = COLORS["button_off"], COLORS["text_dim"]
            elif i == self.selected:
                color, text_color = COLORS["button_sel"], COLORS["text"]
            else:
                color, text_color = COLORS["button"], COLORS["text"]
            pygame.draw.rect(surface, color, b.rect, border_radius=8)
            pygame.draw.rect(surface, COLORS["wall_dark"], b.rect, 2, border_radius=8)
            if b.stars is None:
                draw_text(surface, font, b.label, text_color, center=b.rect.center)
            else:
                draw_text(surface, font, b.label, text_color, midleft=(b.rect.x + 16, b.rect.centery))
                for s in range(3):
                    draw_star(surface, (b.rect.right - 90 + s * 28, b.rect.centery), 10, filled=s < b.stars)
