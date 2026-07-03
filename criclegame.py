"""
Circle Dodge — move your circle, collect gold, avoid red enemies.
Controls: Arrow keys or WASD to move. R to restart after game over.
"""

import math
import random
import sys

try:
    import pygame
except ImportError:
    print("Pygame is required. Install it with: pip install pygame")
    sys.exit(1)

# --- Settings ---
WIDTH, HEIGHT = 800, 600
FPS = 60
PLAYER_RADIUS = 22
PLAYER_SPEED = 5.5
ENEMY_COUNT = 6
ENEMY_MIN_RADIUS = 14
ENEMY_MAX_RADIUS = 28
ENEMY_SPEED = 2.2
COLLECTIBLE_COUNT = 4
COLLECTIBLE_RADIUS = 10
COLLECTIBLE_VALUE = 10
SPAWN_MARGIN = 40

# Colors
BG = (18, 18, 28)
PLAYER_COLOR = (80, 220, 140)
ENEMY_COLOR = (240, 70, 80)
COLLECTIBLE_COLOR = (255, 210, 60)
TEXT_COLOR = (230, 230, 240)
RING_COLOR = (60, 60, 90)


def clamp(value, low, high):
    return max(low, min(high, value))


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def random_position(radius):
    return (
        random.randint(SPAWN_MARGIN + radius, WIDTH - SPAWN_MARGIN - radius),
        random.randint(SPAWN_MARGIN + radius, HEIGHT - SPAWN_MARGIN - radius),
    )


def far_from(pos, others, min_dist):
    return all(distance(pos, other) >= min_dist for other in others)


class Circle:
    def __init__(self, x, y, radius, color, speed=(0, 0)):
        self.x = x
        self.y = y
        self.radius = radius
        self.color = color
        self.vx, self.vy = speed

    @property
    def center(self):
        return (self.x, self.y)

    def move(self, dx=0, dy=0):
        self.x = clamp(self.x + dx, self.radius, WIDTH - self.radius)
        self.y = clamp(self.y + dy, self.radius, HEIGHT - self.radius)

    def bounce_walls(self):
        if self.x - self.radius <= 0 or self.x + self.radius >= WIDTH:
            self.vx *= -1
        if self.y - self.radius <= 0 or self.y + self.radius >= HEIGHT:
            self.vy *= -1
        self.x = clamp(self.x, self.radius, WIDTH - self.radius)
        self.y = clamp(self.y, self.radius, HEIGHT - self.radius)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.bounce_walls()

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
        highlight = tuple(min(255, c + 40) for c in self.color)
        pygame.draw.circle(
            surface,
            highlight,
            (int(self.x - self.radius * 0.25), int(self.y - self.radius * 0.25)),
            max(2, self.radius // 4),
        )


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Circle Dodge")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 24)
        self.big_font = pygame.font.SysFont("consolas", 42, bold=True)
        self.reset()

    def reset(self):
        self.player = Circle(WIDTH // 2, HEIGHT // 2, PLAYER_RADIUS, PLAYER_COLOR)
        self.score = 0
        self.alive = True
        self.enemies = []
        self.collectibles = []
        self._spawn_enemies()
        self._spawn_collectibles()

    def _spawn_enemies(self):
        self.enemies.clear()
        occupied = [self.player.center]
        for _ in range(ENEMY_COUNT):
            for _ in range(50):
                radius = random.randint(ENEMY_MIN_RADIUS, ENEMY_MAX_RADIUS)
                pos = random_position(radius)
                if far_from(pos, occupied, radius + PLAYER_RADIUS + 80):
                    angle = random.uniform(0, math.tau)
                    speed = ENEMY_SPEED * random.uniform(0.7, 1.3)
                    enemy = Circle(
                        pos[0],
                        pos[1],
                        radius,
                        ENEMY_COLOR,
                        (math.cos(angle) * speed, math.sin(angle) * speed),
                    )
                    self.enemies.append(enemy)
                    occupied.append(pos)
                    break

    def _spawn_collectibles(self):
        self.collectibles.clear()
        occupied = [self.player.center] + [e.center for e in self.enemies]
        for _ in range(COLLECTIBLE_COUNT):
            for _ in range(50):
                pos = random_position(COLLECTIBLE_RADIUS)
                if far_from(pos, occupied, 60):
                    self.collectibles.append(
                        Circle(pos[0], pos[1], COLLECTIBLE_RADIUS, COLLECTIBLE_COLOR)
                    )
                    occupied.append(pos)
                    break

    def handle_input(self):
        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += PLAYER_SPEED
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= PLAYER_SPEED
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += PLAYER_SPEED

        if dx and dy:
            scale = 1 / math.sqrt(2)
            dx *= scale
            dy *= scale

        if self.alive:
            self.player.move(dx, dy)

    def update(self):
        if not self.alive:
            return

        for enemy in self.enemies:
            enemy.update()

        for enemy in self.enemies:
            if distance(self.player.center, enemy.center) < self.player.radius + enemy.radius:
                self.alive = False
                return

        remaining = []
        for item in self.collectibles:
            if distance(self.player.center, item.center) < self.player.radius + item.radius:
                self.score += COLLECTIBLE_VALUE
            else:
                remaining.append(item)
        self.collectibles = remaining

        if not self.collectibles:
            self._spawn_collectibles()

    def draw(self):
        self.screen.fill(BG)
        pygame.draw.rect(self.screen, RING_COLOR, (8, 8, WIDTH - 16, HEIGHT - 16), 2)

        for item in self.collectibles:
            pulse = 1 + 0.15 * math.sin(pygame.time.get_ticks() * 0.008 + item.x)
            r = int(item.radius * pulse)
            pygame.draw.circle(self.screen, COLLECTIBLE_COLOR, (int(item.x), int(item.y)), r)

        for enemy in self.enemies:
            enemy.draw(self.screen)

        self.player.draw(self.screen)

        score_surf = self.font.render(f"Score: {self.score}", True, TEXT_COLOR)
        self.screen.blit(score_surf, (20, 16))

        hint = self.font.render("Arrow keys / WASD to move", True, (140, 140, 160))
        self.screen.blit(hint, (20, HEIGHT - 36))

        if not self.alive:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 140))
            self.screen.blit(overlay, (0, 0))

            title = self.big_font.render("Game Over", True, (255, 120, 120))
            final = self.font.render(f"Final score: {self.score}", True, TEXT_COLOR)
            restart = self.font.render("Press R to restart   |   Esc to quit", True, TEXT_COLOR)

            self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50)))
            self.screen.blit(final, final.get_rect(center=(WIDTH // 2, HEIGHT // 2)))
            self.screen.blit(restart, restart.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40)))

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if event.key == pygame.K_r and not self.alive:
                        self.reset()

            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)

        pygame.quit()


if __name__ == "__main__":
    Game().run()
    
