"""Base classes for screens. (Dev 2)

A Scene is one screen. The App calls handle_event(), update() and draw() on the
current scene, and a scene switches screens with self.app.change_scene(...).
"""
import pygame

from ui import dim


class Scene:
    def __init__(self, app):
        self.app = app

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        pass


class OverlayScene(Scene):
    """A screen drawn on top of a frozen copy of the game (pause, caught, complete)."""

    def __init__(self, app, snapshot):
        super().__init__(app)
        self.snapshot = snapshot

    def draw_background(self, surface):
        if self.snapshot:
            surface.blit(self.snapshot, (0, 0))
        dim(surface, 160)
