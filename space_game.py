import os
import random
import sys
import pygame

try:
    pygame.mixer.pre_init(44100, -16, 2, 512)
except Exception:
    pass

pygame.init()
pygame.mixer.init()


WIDTH = 600
HEIGHT = 800
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Shmup: Final Edition")
CLOCK = pygame.time.Clock()
FPS = 60

# Цветовая палитра
BLACK = (10, 10, 20)
GREEN = (50, 255, 50)
YELLOW = (255, 215, 0)
RED = (255, 50, 50)
WHITE = (255, 255, 255)
ORANGE = (255, 128, 0)
CYAN = (0, 220, 255)
PURPLE = (147, 112, 219)
BLUE = (0, 100, 255)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")

print(f"\n--- СИСТЕМНЫЙ ЛОГ ЗАГРУЗКИ РЕСУРСОВ ---")
print(f"Папка проекта: {BASE_DIR}")
print(f"Папка assets: {ASSETS_DIR}\n")

# АДАПТИВНАЯ ЗАГРУЗКА ИЗОБРАЖЕНИЙ (БЕЗ ИСКАЖЕНИЙ)

def load_smart_image(filename, max_dim, fallback_draw_func):
    path = os.path.join(ASSETS_DIR, filename)
    
    # Поиск файла без учета регистра (png / PNG)
    if not os.path.exists(path):
        filename_lower = filename.lower()
        if os.path.exists(ASSETS_DIR):
            for file in os.listdir(ASSETS_DIR):
                if file.lower() == filename_lower:
                    path = os.path.join(ASSETS_DIR, file)
                    break

    if os.path.exists(path):
        try:
            img = pygame.image.load(path).convert_alpha()
            orig_w, orig_h = img.get_size()
            
            if orig_w > orig_h:
                new_w = max_dim
                new_h = int(max_dim * (orig_h / orig_w))
            else:
                new_h = max_dim
                new_w = int(max_dim * (orig_w / orig_h))
                
            print(f"[ УСПЕХ ] Загружен файл: {filename} -> {new_w}x{new_h}")
            return pygame.transform.scale(img, (new_w, new_h))
        except Exception as e:
            print(f"[ ОШИБКА ] Файл {filename} найден, но поврежден: {e}")
    else:
        print(f"[ ЗАГЛУШКА ] Файл '{filename}' НЕ найден в {ASSETS_DIR}. Создана геометрия.")
    
    surface = pygame.Surface((max_dim, max_dim), pygame.SRCALPHA)
    fallback_draw_func(surface, max_dim, max_dim)
    return surface


# ЗАГРУЗКА АУДИОФАЙЛОВ

def load_sound(filename, volume=0.3):
    path = os.path.join(ASSETS_DIR, "sounds", filename)
    if os.path.exists(path):
        try:
            sound = pygame.mixer.Sound(path)
            sound.set_volume(volume)
            print(f"[ УСПЕХ ] Загружен звук: sounds/{filename}")
            return sound
        except Exception:
            return None
    return None

SOUND_LASER = load_sound("laser.wav", 0.1)
SOUND_EXPLOSION = load_sound("explosion.wav", 0.2)
SOUND_POWERUP = load_sound("powerup.wav", 0.3)

# Запуск фонового трека
music_loaded = False
sounds_dir = os.path.join(ASSETS_DIR, "sounds")
if os.path.exists(sounds_dir):
    for file in os.listdir(sounds_dir):
        if file.lower().startswith("music") and file.lower().endswith((".ogg", ".wav", ".mp3")):
            music_path = os.path.join(sounds_dir, file)
            try:
                pygame.mixer.music.load(music_path)
                pygame.mixer.music.set_volume(0.15)
                pygame.mixer.music.play(-1)
                print(f"[ УСПЕХ ] Запущена фоновая музыка: sounds/{file}")
                music_loaded = True
                break
            except Exception:
                pass
print(f"---------------------------------------\n")


# 🌌 СИСТЕМА ЖИВОГО ЗВЕЗДНОГО НЕБА

class Starfield:

    def __init__(self, count=150):
        self.stars = []
        for _ in range(count):
            size = random.choice([1, 2, 3])
            speed = size * 0.7
            brightness = random.randint(140, 255)
            self.stars.append(
                [
                    random.randint(0, WIDTH),
                    random.randint(0, HEIGHT),
                    size,
                    speed,
                    brightness,
                ]
            )

    def update(self):
        for star in self.stars:
            star[1] += star[3]  
            if star[1] > HEIGHT:
                star[0] = random.randint(0, WIDTH)
                star[1] = 0

    def draw(self, surface):
        surface.fill(BLACK)
        for star in self.stars:
            color = (star[4], star[4], star[4])
            pygame.draw.circle(surface, color, (int(star[0]), int(star[1])), star[2])



# 💥 СИСТЕМА ЧАСТИЦ (ВЗРЫВЫ)

class Particle(pygame.sprite.Sprite):

    def __init__(self, x, y, color):
        super().__init__()
        self.image = pygame.Surface((4, 4), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (2, 2), 2)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed_x = random.uniform(-4, 4)
        self.speed_y = random.uniform(-4, 4)
        self.lifetime = random.randint(20, 45)

    def update(self):
        self.rect.x += self.speed_x
        self.rect.y += self.speed_y
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.kill()


def create_explosion(x, y, color=ORANGE, count=25):
    if SOUND_EXPLOSION:
        SOUND_EXPLOSION.play()
    for _ in range(count):
        p = Particle(x, y, random.choice([color, YELLOW, RED]))
        all_sprites.add(p)

# КЛАССЫ СНАРЯДОВ

class Bullet(pygame.sprite.Sprite):

    def __init__(self, x, y, speed_x):
        super().__init__()
        
        def draw_fallback(surf, w, h):
            pygame.draw.rect(surf, YELLOW, (0, 0, w, h), border_radius=3)
            
        self.image = load_smart_image("bullet.png", 25, draw_fallback)
        self.rect = self.image.get_rect(centerx=x, bottom=y)
        self.speed_y = -14
        self.speed_x = speed_x

    def update(self):
        self.rect.y += self.speed_y
        self.rect.x += self.speed_x
        if self.rect.bottom < 0 or self.rect.left < 0 or self.rect.right > WIDTH:
            self.kill()


class EnemyBullet(pygame.sprite.Sprite):

    def __init__(self, x, y, speed_x=0, speed_y=8):
        super().__init__()
        self.image = pygame.Surface((6, 18), pygame.SRCALPHA)
        pygame.draw.rect(self.image, RED, (0, 0, 6, 18), border_radius=3)
        self.rect = self.image.get_rect(centerx=x, top=y)
        self.speed_x = speed_x
        self.speed_y = speed_y

    def update(self):
        self.rect.y += self.speed_y
        self.rect.x += self.speed_x
        if (
            self.rect.top > HEIGHT
            or self.rect.right < 0
            or self.rect.left > WIDTH
        ):
            self.kill()



# КЛАСС ВЫПАДАЮЩИХ БОНУСОВ

class Powerup(pygame.sprite.Sprite):

    def __init__(self, x, y, type):
        super().__init__()
        self.type = type  

        def draw_fallback(surf, w, h):
            color = CYAN if type == "weapon" else BLUE
            pygame.draw.polygon(surf, color, [(w//2, 0), (w, h//2), (w//2, h), (0, h//2)])

        self.image = load_smart_image(f"{type}.png", 30, draw_fallback)
        self.rect = self.image.get_rect(centerx=x, centery=y)
        self.speed = 2.5

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.kill()

# КЛАСС ИГРОКА 

class Player(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()
        
        def draw_fallback(surf, w, h):
            pygame.draw.polygon(surf, GREEN, [(w//2, 0), (0, h), (w//2, int(h*0.8)), (w, h)])
            
        self.image = load_smart_image("player.png", 50, draw_fallback)
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 20))
        self.speed = 6
        self.shoot_delay = 250
        self.last_shot = pygame.time.get_ticks()
        self.hp = 100
        self.weapon_level = 1

        self.shield_active = False
        self.shield_expires = 0

    def update(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and self.rect.left > 0:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] and self.rect.right < WIDTH:
            self.rect.x += self.speed
        if keys[pygame.K_UP] and self.rect.top > 0:
            self.rect.y -= self.speed
        if keys[pygame.K_DOWN] and self.rect.bottom < HEIGHT:
            self.rect.y += self.speed

        if keys[pygame.K_SPACE]:
            self.shoot()

        if self.shield_active and pygame.time.get_ticks() > self.shield_expires:
            self.shield_active = False

    def shoot(self):
        now = pygame.time.get_ticks()
        if now - self.last_shot > self.shoot_delay:
            self.last_shot = now
            if SOUND_LASER:
                SOUND_LASER.play()

            if self.weapon_level == 1:
                b = Bullet(self.rect.centerx, self.rect.top, 0)
                all_sprites.add(b)
                bullets.add(b)
            elif self.weapon_level == 2:
                b1 = Bullet(self.rect.left + 5, self.rect.top + 10, 0)
                b2 = Bullet(self.rect.right - 5, self.rect.top + 10, 0)
                all_sprites.add(b1, b2)
                bullets.add(b1, b2)
            elif self.weapon_level >= 3:
                b1 = Bullet(self.rect.centerx, self.rect.top, 0)
                b2 = Bullet(self.rect.left, self.rect.top, -2)
                b3 = Bullet(self.rect.right, self.rect.top, 2)
                all_sprites.add(b1, b2, b3)
                bullets.add(b1, b2, b3)
                if self.weapon_level >= 4:
                    b4 = Bullet(self.rect.left, self.rect.top, -4)
                    b5 = Bullet(self.rect.right, self.rect.top, 4)
                    all_sprites.add(b4, b5)
                    bullets.add(b4, b5)

# КЛАССЫ КОРАБЛЕЙ ПРОТИВНИКА

class Enemy(pygame.sprite.Sprite):

    def __init__(self, speed_bonus=0):
        super().__init__()
        
        def draw_fallback(surf, w, h):
            pygame.draw.polygon(surf, RED, [(w//2, 0), (w, int(h*0.3)), (int(w*0.8), h), (int(w*0.2), h), (0, int(h*0.3))])

        self.image = load_smart_image("enemy.png", 40, draw_fallback)
        self.rect = self.image.get_rect()
        self.rect.x = random.randint(0, WIDTH - self.rect.width)
        self.rect.y = random.randint(-150, -40)
        self.speed = random.randint(2, 4) + speed_bonus
        self.shoot_delay = random.randint(1500, 3000)
        self.last_shot = pygame.time.get_ticks() + random.randint(0, 1000)

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.rect.x = random.randint(0, WIDTH - self.rect.width)
            self.rect.y = random.randint(-150, -40)

        now = pygame.time.get_ticks()
        if now - self.last_shot > self.shoot_delay:
            self.last_shot = now
            if self.rect.bottom > 0 and self.rect.top < HEIGHT:
                eb = EnemyBullet(self.rect.centerx, self.rect.bottom)
                all_sprites.add(eb)
                enemy_bullets.add(eb)


class FastEnemy(pygame.sprite.Sprite):

    def __init__(self, speed_bonus=0):
        super().__init__()
        
        def draw_fallback(surf, w, h):
            pygame.draw.polygon(surf, YELLOW, [(w//2, 0), (w, h), (w//2, int(h*0.75)), (0, h)])

        # Ищет файл fast.png в папке assets!
        self.image = load_smart_image("fast.png", 28, draw_fallback)
        self.rect = self.image.get_rect()
        self.rect.x = random.randint(0, WIDTH - self.rect.width)
        self.rect.y = random.randint(-200, -50)
        self.speed = random.randint(5, 8) + speed_bonus

    def update(self):
        self.rect.y += self.speed
        if self.rect.top > HEIGHT:
            self.rect.x = random.randint(0, WIDTH - self.rect.width)
            self.rect.y = random.randint(-200, -50)


class Boss(pygame.sprite.Sprite):

    def __init__(self):
        super().__init__()
        
        def draw_fallback(surf, w, h):
            pygame.draw.polygon(surf, PURPLE, [(w//2, h), (w, int(h*0.25)), (int(w*0.87), 0), (w//2, int(h*0.37)), (int(w*0.13), 0), (0, int(h*0.25))])
            pygame.draw.rect(surf, RED, (int(w*0.37), int(h*0.25), int(w*0.25), int(h*0.18)), border_radius=4)

        self.image = load_smart_image("boss.png", 160, draw_fallback)
        self.rect = self.image.get_rect(centerx=WIDTH // 2, y=-120)
        self.speed_x = 3
        self.speed_y = 2
        self.hp = 300
        self.max_hp = 300
        self.shoot_delay = 1000
        self.last_shot = pygame.time.get_ticks()

    def update(self):
        if self.rect.y < 80:
            self.rect.y += self.speed_y
        else:
            self.rect.x += self.speed_x
            if self.rect.right >= WIDTH or self.rect.left <= 0:
                self.speed_x = -self.speed_x

            now = pygame.time.get_ticks()
            if now - self.last_shot > self.shoot_delay:
                self.last_shot = now
                b1 = EnemyBullet(self.rect.centerx, self.rect.bottom, speed_x=0)
                b2 = EnemyBullet(self.rect.left + 20, self.rect.bottom, speed_x=-2)
                b3 = EnemyBullet(self.rect.right - 20, self.rect.bottom, speed_x=2)
                all_sprites.add(b1, b2, b3)
                enemy_bullets.add(b1, b2, b3)


# ИНТЕРФЕЙС
FONT_UI = pygame.font.SysFont("Arial", 22, bold=True)
FONT_OVER = pygame.font.SysFont("Arial", 46, bold=True)


def draw_ui():
    global score, difficulty_level
    score_surf = FONT_UI.render(f"SCORE: {score}  |  LEVEL: {difficulty_level}", True, WHITE)
    SCREEN.blit(score_surf, (15, 15))

    weapon_surf = FONT_UI.render(f"WEAPON LVL: {player.weapon_level}", True, CYAN)
    SCREEN.blit(weapon_surf, (15, 45))

    if player.shield_active:
        time_left = max(0, (player.shield_expires - pygame.time.get_ticks()) // 1000)
        shield_surf = FONT_UI.render(f"SHIELD: {time_left}s", True, BLUE)
        SCREEN.blit(shield_surf, (15, 75))

    # Шкала прочности игрока
    pygame.draw.rect(SCREEN, WHITE, (WIDTH - 165, 15, 150, 18), 2)
    hp_width = int((player.hp / 100) * 146)
    if hp_width > 0:
        hp_color = GREEN if player.hp > 50 else (YELLOW if player.hp > 25 else RED)
        pygame.draw.rect(SCREEN, hp_color, (WIDTH - 163, 17, hp_width, 14))

    # Полоса щитов Босса
    if boss:
        boss_label = FONT_UI.render("BOSS CORE", True, PURPLE)
        SCREEN.blit(boss_label, (WIDTH // 2 - 45, 45))
        pygame.draw.rect(SCREEN, WHITE, (WIDTH // 2 - 100, 70, 200, 14), 2)
        boss_hp_width = int((boss.hp / boss.max_hp) * 196)
        if boss_hp_width > 0:
            pygame.draw.rect(SCREEN, PURPLE, (WIDTH // 2 - 98, 72, boss_hp_width, 10))


def draw_game_over_screen():
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    SCREEN.blit(overlay, (0, 0))

    over_surf = FONT_OVER.render("GAME OVER", True, RED)
    over_rect = over_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50))

    restart_surf = FONT_UI.render("Нажмите [ R ] для перезапуска раунда", True, WHITE)
    restart_rect = restart_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20))

    SCREEN.blit(over_surf, over_rect)
    SCREEN.blit(restart_surf, restart_rect)


def draw_player_shield():
    if player.shield_active:
        pygame.draw.circle(SCREEN, BLUE, player.rect.center, 34, 2)

# ЛОГИКА СБРОСА И ИГРОВОЙ ЦИКЛ
def reset_game():
    global score, difficulty_level, enemy_speed_modifier, player, boss, boss_spawned, game_over

    all_sprites.empty()
    bullets.empty()
    enemies.empty()
    enemy_bullets.empty()
    powerups.empty()

    player = Player()
    all_sprites.add(player)

    score = 0
    difficulty_level = 1
    enemy_speed_modifier = 0
    boss = None
    boss_spawned = False
    game_over = False

    for _ in range(4):
        enemy = Enemy(enemy_speed_modifier)
        all_sprites.add(enemy)
        enemies.add(enemy)


all_sprites = pygame.sprite.Group()
bullets = pygame.sprite.Group()
enemies = pygame.sprite.Group()
enemy_bullets = pygame.sprite.Group()
powerups = pygame.sprite.Group()

starfield = Starfield(140)
player = None
boss = None
boss_spawned = False
game_over = False

reset_game()

running = True
while running:
    CLOCK.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if game_over and event.key == pygame.K_r:
                reset_game()

    starfield.update()

    if not game_over:
        all_sprites.update()

        if difficulty_level % 3 == 0 and not boss_spawned:
            boss_spawned = True
            for enemy in enemies:
                enemy.kill()
            boss = Boss()
            all_sprites.add(boss)

        if not boss_spawned:
            new_difficulty = (score // 200) + 1
            if new_difficulty > difficulty_level:
                difficulty_level = new_difficulty
                enemy_speed_modifier += 0.5

                if difficulty_level % 3 != 0:
                    if difficulty_level % 2 == 0 and len(enemies) < 8:
                        e = Enemy(enemy_speed_modifier)
                        all_sprites.add(e)
                        enemies.add(e)
                    if difficulty_level >= 2:
                        fe = FastEnemy(enemy_speed_modifier)
                        all_sprites.add(fe)
                        enemies.add(fe)

        # КОЛЛИЗИИ: ОГОНЬ ИГРОКА -> ВСЕ ВРАГИ
        hits = pygame.sprite.groupcollide(enemies, bullets, True, True)
        for hit in hits:
            score += 10
            exp_color = YELLOW if isinstance(hit, FastEnemy) else RED
            create_explosion(hit.rect.centerx, hit.rect.centery, exp_color)

            # Генерация бонусов с новыми именами
            rand = random.random()
            if rand < 0.20:
                p_up = Powerup(hit.rect.centerx, hit.rect.centery, "weapon")
                all_sprites.add(p_up)
                powerups.add(p_up)
            elif rand < 0.30:
                p_up = Powerup(hit.rect.centerx, hit.rect.centery, "shield")
                all_sprites.add(p_up)
                powerups.add(p_up)

            if not boss_spawned:
                new_enemy = FastEnemy(enemy_speed_modifier) if isinstance(hit, FastEnemy) else Enemy(enemy_speed_modifier)
                all_sprites.add(new_enemy)
                enemies.add(new_enemy)

        # КОЛЛИЗИИ: ОГОНЬ ИГРОКА -> БОСС
        if boss:
            boss_hits = pygame.sprite.spritecollide(boss, bullets, True)
            for hit in boss_hits:
                if boss is None:
                    break
                boss.hp -= 10
                create_explosion(hit.rect.centerx, hit.rect.centery, ORANGE, 5)

                if boss.hp <= 0:
                    create_explosion(boss.rect.centerx, boss.rect.centery, PURPLE, 80)
                    score += 150
                    boss.kill()
                    boss = None
                    boss_spawned = False
                    difficulty_level += 1
                    for _ in range(4):
                        new_enemy = Enemy(enemy_speed_modifier)
                        all_sprites.add(new_enemy)
                        enemies.add(new_enemy)
                    break

        # КОЛЛИЗИИ: ИГРОК -> БОНУСЫ
        powerup_hits = pygame.sprite.spritecollide(player, powerups, True)
        for p_up in powerup_hits:
            if SOUND_POWERUP:
                SOUND_POWERUP.play()
            if p_up.type == "weapon":
                if player.weapon_level < 4:
                    player.weapon_level += 1
                player.hp = min(100, player.hp + 10)
            elif p_up.type == "shield":
                player.shield_active = True
                player.shield_expires = pygame.time.get_ticks() + 6000

        # КОЛЛИЗИИ: ИГРОК <- АТАКИ ВРАГОВ
        bullet_hits = pygame.sprite.spritecollide(player, enemy_bullets, True)
        for hit in bullet_hits:
            create_explosion(hit.rect.centerx, hit.rect.centery, YELLOW)
            if not player.shield_active:
                player.hp -= 15
                player.weapon_level = max(1, player.weapon_level - 1)
            if player.hp <= 0:
                game_over = True

        # КОЛЛИЗИИ: ИГРОК <- ТАРАН ВРАГОВ
        enemy_hits = pygame.sprite.spritecollide(player, enemies, True)
        for hit in enemy_hits:
            create_explosion(hit.rect.centerx, hit.rect.centery, GREEN)
            if not player.shield_active:
                player.hp -= 20
                player.weapon_level = max(1, player.weapon_level - 1)

            if not boss_spawned:
                new_enemy = FastEnemy(enemy_speed_modifier) if isinstance(hit, FastEnemy) else Enemy(enemy_speed_modifier)
                all_sprites.add(new_enemy)
                enemies.add(new_enemy)

            if player.hp <= 0:
                game_over = True

        # КОЛЛИЗИИ: ИГРОК <- ТАРАН БОССА
        if boss and pygame.sprite.collide_rect(player, boss):
            if not player.shield_active:
                player.hp = 0
                game_over = True
            else:
                player.rect.y += 40

    # ОТРЕСОВКА ВСЕХ СЛОЕВ
    starfield.draw(SCREEN)
    all_sprites.draw(SCREEN)
    draw_player_shield()
    draw_ui()

    if game_over:
        draw_game_over_screen()

    pygame.display.flip()

pygame.quit()
sys.exit()
