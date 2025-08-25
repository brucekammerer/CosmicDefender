import os
import random

import pygame


WIDTH = 1024
HEIGHT = 768
FPS = 60
ASSETS_PATH = "./assets"
IMAGES_PATH = os.path.join(ASSETS_PATH, "images")
EXPLOSION_PATH = os.path.join(IMAGES_PATH, "explosion")
FONTS_PATH = os.path.join(ASSETS_PATH, "fonts")
SOUNDS_PATH = os.path.join(ASSETS_PATH, "audio")


def sign(n):
    return 1 if n > 0 else (-1 if n < 0 else 0)


class BSprite(pygame.sprite.Sprite):
    def __init__(self, *groups):
        super().__init__(*groups)

    @classmethod
    def _load_image(cls, path):
        if cls.image is None:
            cls.image = pygame.image.load(path).convert_alpha()

    def play_sound(self, volume=1.0):
        self.sound.set_volume(volume)
        self.sound.play()

    def _load_sound(self, path):
        if self.sound is None:
            self.sound = pygame.mixer.Sound(path)


class Ship(BSprite):
    image = None
    image_path = os.path.join(IMAGES_PATH, "player.png")
    initial_pos = (WIDTH / 2, HEIGHT - 108)

    def __init__(self, *groups):
        super().__init__(groups[0])
        self.groups = groups
        self._load_image(self.image_path)
        self.rect = self.image.get_frect(midbottom=self.initial_pos)
        self.velocity = 300
        self.direction = pygame.math.Vector2(0, 0)
        self.can_shoot = True
        self.cooldown_duration = 400
        self.shot_at = 0
        self.mask = pygame.mask.from_surface(self.image)

    def update(self, delta):
        self._update_direction()
        self.rect.center += self.direction * self.velocity * delta
        self._clamp_position()
        self._handle_shooting()

    def collides_with_meteor(self, all_meteors):
        return bool(
            pygame.sprite.spritecollide(
                self, all_meteors, dokill=False, collided=pygame.sprite.collide_mask
            )
        )

    def _update_direction(self):
        direction = pygame.math.Vector2()
        pressed_keys_list = pygame.key.get_pressed()
        direction.x = int(pressed_keys_list[pygame.K_d]) - int(
            pressed_keys_list[pygame.K_a]
        )
        direction.y = int(pressed_keys_list[pygame.K_s]) - int(
            pressed_keys_list[pygame.K_w]
        )
        if direction.length() > 1.0:
            direction = direction.normalize()
        self.direction = direction

    def _clamp_position(self):
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH
        elif self.rect.left < 0:
            self.rect.left = 0
        if self.rect.bottom > HEIGHT:
            self.rect.bottom = HEIGHT
        elif self.rect.top < 0:
            self.rect.top = 0

    def _handle_shooting(self):
        if self.can_shoot:
            shoot_key_pressed = pygame.key.get_just_pressed()[pygame.K_SPACE]
            if shoot_key_pressed:
                self._shoot()
                self.shot_at = pygame.time.get_ticks()
                self.can_shoot = False
        else:
            difference = pygame.time.get_ticks() - self.shot_at
            self.can_shoot = difference > self.cooldown_duration

    def _shoot(self):
        laser = Laser(self.rect.midtop, *self.groups)
        laser.play_sound()


class Laser(BSprite):
    image = None
    sound = None
    sound_path = os.path.join(SOUNDS_PATH, "laser.wav")
    image_path = os.path.join(IMAGES_PATH, "laser.png")

    def __init__(self, pos, *groups):
        super().__init__(*groups)
        self._load_image(self.image_path)
        self._load_sound(self.sound_path)
        self.rect = self.image.get_frect(midbottom=pos)
        self.velocity = -400

    def update(self, delta):
        self.rect.y += self.velocity * delta
        if self.rect.bottom < 0:
            self.kill()

    def handle_collisions(self, all_meteors):
        has_collided = False
        for meteor in all_meteors:
            if pygame.sprite.collide_rect(self, meteor):
                has_collided = True
                meteor.play_sound()
                meteor.kill()
        return has_collided


class Star(BSprite):
    image = None
    image_path = os.path.join(IMAGES_PATH, "star.png")

    def __init__(self, *groups):
        super().__init__(*groups)
        self._load_image(self.image_path)
        self.rect = self.image.get_frect()
        self._set_radnom_position()

    def _set_radnom_position(self):
        x_max = WIDTH - int(self.rect.width)
        y_max = HEIGHT - int(self.rect.height)
        self.rect.topleft = pygame.math.Vector2(
            random.randint(0, x_max), random.randint(0, y_max)
        )

    @classmethod
    def create_stars(cls, amount, *groups):
        for _ in range(amount):
            cls(*groups)


class Meteor(BSprite):
    image = None
    sound = None
    image_path = os.path.join(IMAGES_PATH, "meteor.png")
    sound_path = os.path.join(SOUNDS_PATH, "explosion.wav")

    def __init__(self, *groups):
        super().__init__(*groups)
        self._load_image(self.image_path)
        self._load_sound(self.sound_path)
        self.original_image = self.image
        self.rect = self.image.get_frect()
        self._set_random_position()
        self.velocity = random.randint(200, 300)
        self.direction = pygame.math.Vector2(random.uniform(-0.5, 0.5), 1).normalize()
        self.angle = 0
        self.spin_rate = random.randint(-200, 200)
        self.spin_sign = sign(self.spin_rate)

    def update(self, delta):
        self._rotate(delta)
        self._move(delta)
        if self.rect.top > HEIGHT:
            self.kill()

    def _rotate(self, delta):
        if self.spin_rate != 0:
            self._update_angle(delta)
            self.image = pygame.transform.rotozoom(self.original_image, self.angle, 1.0)
            old_rect = self.rect
            self.rect = self.image.get_rect(center=old_rect.center)

    def _move(self, delta):
        self.rect.center += self.direction * self.velocity * delta

    def _update_angle(self, delta):
        self.angle += self.spin_rate * delta
        self.angle = abs(self.angle) % 360 * self.spin_sign

    def _set_random_position(self):
        self.rect.bottomleft = (
            random.randint(0, WIDTH - int(self.rect.width)),
            random.randint(-200, -100),
        )


class ExplosionAnimation(pygame.sprite.Sprite):
    frames = []

    def __init__(self, pos, *groups):
        super().__init__(*groups)
        self._load_frames()
        self.image = self.frames[0]
        self.rect = self.image.get_frect(center=pos)
        self.frame_rate = 50
        self.frame_index = 0

    def update(self, delta):
        self.frame_index += self.frame_rate * delta
        if self.frame_index < len(self.frames):
            self.image = self.frames[int(self.frame_index)]
        else:
            self.kill()

    @classmethod
    def _load_frames(cls):
        if not cls.frames:
            cls.frames = [
                pygame.image.load(
                    os.path.join(EXPLOSION_PATH, f"{i}.png")
                ).convert_alpha()
                for i in range(0, 21)
            ]


def handle_all_lasers_collisions(all_sprites, all_lasers, all_meteors):
    collided_lasers = []
    for laser in all_lasers:
        has_collided = laser.handle_collisions(all_meteors)
        if has_collided:
            collided_lasers.append(laser)
    for laser in collided_lasers:
        ExplosionAnimation(laser.rect.midtop, all_sprites)
        laser.kill()


def render_score(screen, padding=16, offset=24):
    score = pygame.time.get_ticks() // 100
    fg_color = (205, 205, 205)
    if not hasattr(render_score, "font"):
        render_score.font = pygame.freetype.Font(
            os.path.join(FONTS_PATH, "Oxanium-Bold.ttf"), 36
        )
    surf, rect = render_score.font.render(
        str(score),
        fgcolor=fg_color,
    )
    frame = rect.inflate(padding * 2, padding * 2)
    frame.midbottom = (WIDTH / 2, HEIGHT - offset)
    pygame.draw.rect(
        screen,
        fg_color,
        frame,
        padding // 4,
        padding // 2,
    )
    screen.blit(surf, frame.move(padding, padding))


def play_bg_music():
    bg_music = pygame.mixer.Sound(os.path.join(SOUNDS_PATH, "game_music.wav"))
    bg_music.set_volume(0.4)
    bg_music.play(loops=-1)


pygame.init()
clock = pygame.time.Clock()
pygame.display.set_caption("Space Shooter")
screen = pygame.display.set_mode((WIDTH, HEIGHT))

SPAWN_METEOR_EVENT = pygame.event.custom_type()
pygame.time.set_timer(SPAWN_METEOR_EVENT, 1000)

all_sprites = pygame.sprite.Group()
all_meteors = pygame.sprite.Group()
all_lasers = pygame.sprite.Group()

Star.create_stars(20, all_sprites)
Meteor(all_sprites, all_meteors)
ship = Ship(all_sprites, all_lasers)

play_bg_music()

is_running = True

while is_running:
    delta = clock.tick(FPS) / 1000

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            is_running = False
        if event.type == SPAWN_METEOR_EVENT:
            Meteor(all_sprites, all_meteors)

    all_sprites.update(delta)
    handle_all_lasers_collisions(all_sprites, all_lasers, all_meteors)
    if ship.collides_with_meteor(all_meteors):
        is_running = False

    screen.fill((85, 70, 95))
    all_sprites.draw(screen)
    render_score(screen, 16)

    pygame.display.update()
