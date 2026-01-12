"""
The classic game of flappy bird. Make with python
and pygame. Features pixel perfect collision using masks :o + MUSIQUE !

Date Modified:  Jul 30, 2019
Author: Tech With Tim + Musique ajoutée + Statistiques
"""
import pygame
import random
import os
import time
import sys
import neat
import pickle
from datetime import datetime, date
import json

# ✅ MUSIQUE : Init pygame COMPLET
pygame.init()
pygame.mixer.init()  # ← MUSIQUE ACTIVÉE
pygame.font.init()  # init font

WIN_WIDTH = 600
WIN_HEIGHT = 800
FLOOR = 730
STAT_FONT = pygame.font.SysFont("comicsans", 50)
END_FONT = pygame.font.SysFont("comicsans", 70)
STATS_FONT = pygame.font.SysFont("comicsans", 22)  # Police pour les stats
DRAW_LINES = False

WIN = pygame.display.set_mode((WIN_WIDTH, WIN_HEIGHT))
pygame.display.set_caption("Flappy Bird - MUSIQUE !")

pipe_img = pygame.transform.scale2x(pygame.image.load(os.path.join("imgs","pipe.png")).convert_alpha())
bg_img = pygame.transform.scale(pygame.image.load(os.path.join("imgs","bg.png")).convert_alpha(), (600, 900))
bird_images = [pygame.transform.scale2x(pygame.image.load(os.path.join("imgs","bird" + str(x) + ".png"))) for x in range(1,4)]
base_img = pygame.transform.scale2x(pygame.image.load(os.path.join("imgs","base.png")).convert_alpha())

# ✅ MUSIQUE SIMPLE - 4 LIGNES UNIQUEMENT
try:
    pygame.mixer.music.load("music.mp3")      # Charge music.mp3
    pygame.mixer.music.play(-1)               # Boucle infinie
    pygame.mixer.music.set_volume(0.4)        # Volume 40%
    print("🎵 Musique activée !")
except:
    print("⚠️ music.mp3 manquant - jeu sans son")

gen = 0

# Classe pour gérer les statistiques
class GameStats:
    def __init__(self):
        self.current_score = 0
        self.best_score = 0
        self.success_rate = 0  # en pourcentage
        self.total_games = 0
        self.successful_games = 0
        self.total_time_played = 0  # en secondes
        self.total_pipes_passed = 0
        self.start_time = None
        self.game_start_time = None
        self.today_record = 0
        self.current_date = date.today().isoformat()
        self.load_stats()
        
    def load_stats(self):
        """Charge les statistiques depuis un fichier JSON"""
        try:
            with open("flappy_stats.json", "r") as f:
                data = json.load(f)
                self.best_score = data.get("best_score", 0)
                self.total_games = data.get("total_games", 0)
                self.successful_games = data.get("successful_games", 0)
                self.total_time_played = data.get("total_time_played", 0.0)
                self.total_pipes_passed = data.get("total_pipes_passed", 0)
                self.today_record = data.get("today_record", 0)
                last_date = data.get("last_date", "")
                
                # Réinitialiser le record du jour si c'est un nouveau jour
                if last_date != self.current_date:
                    self.today_record = 0
                
                # Calculer le taux de réussite
                if self.total_games > 0:
                    self.success_rate = int((self.successful_games / self.total_games) * 100)
                else:
                    self.success_rate = 0
                    
        except (FileNotFoundError, json.JSONDecodeError):
            # Fichier non trouvé ou corrompu, créer avec valeurs par défaut
            print("📊 Création d'un nouveau fichier de statistiques...")
            self.save_stats()
    
    def save_stats(self):
        """Sauvegarde les statistiques dans un fichier JSON"""
        data = {
            "best_score": self.best_score,
            "total_games": self.total_games,
            "successful_games": self.successful_games,
            "total_time_played": self.total_time_played,
            "total_pipes_passed": self.total_pipes_passed,
            "today_record": self.today_record,
            "last_date": self.current_date
        }
        with open("flappy_stats.json", "w") as f:
            json.dump(data, f)
    
    def start_game(self):
        """Démarre le chronomètre pour une nouvelle partie"""
        self.game_start_time = time.time()
        self.current_score = 0
        if self.start_time is None:
            self.start_time = time.time()
    
    def end_game(self, score, success):
        """Met à jour les statistiques à la fin d'une partie"""
        if self.game_start_time:
            game_duration = time.time() - self.game_start_time
            self.total_time_played += game_duration

        self.current_score = score
        self.total_games += 1

        if success:
            self.successful_games += 1

        if score > self.best_score:
            self.best_score = score

        if score > self.today_record:
            self.today_record = score

        self.total_pipes_passed += score

        if self.total_games > 0:
            self.success_rate = int((self.successful_games / self.total_games) * 100)

        self.save_stats()
    
    def get_avg_game_time(self):
        """Retourne le temps moyen par partie formaté"""
        if self.total_games == 0:
            return "0m00s"
        avg_seconds = self.total_time_played / self.total_games
        minutes = int(avg_seconds // 60)
        seconds = int(avg_seconds % 60)
        return f"{minutes}m{seconds:02d}s"
    
    def get_pipes_per_second(self):
        """Retourne le nombre de tuyaux par seconde"""
        if self.total_time_played == 0:
            return 0.0
        return round(self.total_pipes_passed / self.total_time_played, 1)
    
    def get_current_game_time(self):
        """Retourne le temps écoulé dans la partie actuelle"""
        if self.game_start_time:
            return int(time.time() - self.game_start_time)
        return 0

# Créer une instance globale des statistiques
stats = GameStats()

class Bird:
    MAX_ROTATION = 25
    IMGS = bird_images
    ROT_VEL = 20
    ANIMATION_TIME = 5

    def __init__(self, x, y, bird_id="bird1"):
        self.x = x
        self.y = y
        self.tilt = 0
        self.tick_count = 0
        self.vel = 0
        self.height = self.y
        self.img_count = 0
        self.img = self.IMGS[0]
        self.is_human = False
        self.bird_id = bird_id

    def jump(self):
        self.vel = -5.5
        self.tick_count = 0
        self.height = self.y

    def move(self):
        self.tick_count += 1
        displacement = self.vel*(self.tick_count) + 0.5*(0.8)*(self.tick_count)**2
        if displacement >= 4:
            displacement = (displacement/abs(displacement)) * 4
        if displacement < 0:
            displacement -= 2
        self.y = self.y + displacement

        if displacement < 0 or self.y < self.height + 50:
            if self.tilt < self.MAX_ROTATION:
                self.tilt = self.MAX_ROTATION
        else:
            if self.tilt > -90:
                self.tilt -= self.ROT_VEL

    def draw(self, win):
        self.img_count += 1

        if self.img_count <= self.ANIMATION_TIME:
            self.img = self.IMGS[0]
        elif self.img_count <= self.ANIMATION_TIME*2:
            self.img = self.IMGS[1]
        elif self.img_count <= self.ANIMATION_TIME*3:
            self.img = self.IMGS[2]
        elif self.img_count <= self.ANIMATION_TIME*4:
            self.img = self.IMGS[1]
        elif self.img_count == self.ANIMATION_TIME*4 + 1:
            self.img = self.IMGS[0]
            self.img_count = 0

        if self.tilt <= -80:
            self.img = self.IMGS[1]
            self.img_count = self.ANIMATION_TIME*2

        blitRotateCenter(win, self.img, (self.x, self.y), self.tilt)

    def get_mask(self):
        return pygame.mask.from_surface(self.img)

class Pipe():
    GAP = 450
    VEL = 2.5

    def __init__(self, x):
        self.x = x
        self.height = 0
        self.top = 0
        self.bottom = 0
        self.PIPE_TOP = pygame.transform.flip(pipe_img, False, True)
        self.PIPE_BOTTOM = pipe_img
        self.passed = False
        self.set_height()

    def set_height(self):
        self.height = random.randrange(50, 450)
        self.top = self.height - self.PIPE_TOP.get_height()
        self.bottom = self.height + self.GAP

    def move(self):
        self.x -= self.VEL

    def draw(self, win):
        win.blit(self.PIPE_TOP, (self.x, self.top))
        win.blit(self.PIPE_BOTTOM, (self.x, self.bottom))

    def collide(self, bird):
        bird_mask = bird.get_mask()
        top_mask = pygame.mask.from_surface(self.PIPE_TOP)
        bottom_mask = pygame.mask.from_surface(self.PIPE_BOTTOM)
        top_offset = (self.x - bird.x, self.top - round(bird.y))
        bottom_offset = (self.x - bird.x, self.bottom - round(bird.y))

        b_point = bird_mask.overlap(bottom_mask, bottom_offset)
        t_point = bird_mask.overlap(top_mask, top_offset)

        if b_point or t_point:
            return True
        return False

class Base:
    VEL = 5
    WIDTH = base_img.get_width()
    IMG = base_img

    def __init__(self, y):
        self.y = y
        self.x1 = 0
        self.x2 = self.WIDTH

    def move(self):
        self.x1 -= self.VEL
        self.x2 -= self.VEL
        if self.x1 + self.WIDTH < 0:
            self.x1 = self.x2 + self.WIDTH
        if self.x2 + self.WIDTH < 0:
            self.x2 = self.x1 + self.WIDTH

    def draw(self, win):
        win.blit(self.IMG, (self.x1, self.y))
        win.blit(self.IMG, (self.x2, self.y))

def show_bird_fun_fact(win, score, elapsed_time):
    """Affiche une affiche avec des informations intéressantes sur les oiseaux"""
    
    # Informations sur les oiseaux par score
    bird_facts = {
        5: {
            "title": "🦅 LE FAUCON PÈLERIN",
            "facts": [
                "• L'oiseau le plus rapide du monde",
                "• Peut atteindre 390 km/h en piqué",
                "• Vue 8 fois plus perçante que l'humain",
                "• Chasse d'autres oiseaux en vol"
            ],
            "color": (200, 100, 50),
            "image": "bird2"
        },
        10: {
            "title": "🦜 LE PERROQUET",
            "facts": [
                "• Certains vivent plus de 80 ans",
                "• Se reconnaissent dans un miroir",
                "• Utilisent des outils dans la nature",
                "• Ont des 'empreintes vocales' uniques"
            ],
            "color": (100, 200, 50),
            "image": "bird1"
        },
        15: {
            "title": "🦉 LE HIBOU GRAND-DUC",
            "facts": [
                "• Peut tourner sa tête à 270°",
                "• Vol parfaitement silencieux",
                "• Entend une souris à 30 mètres",
                "• Yeux fixes, doit bouger la tête"
            ],
            "color": (150, 100, 50),
            "image": "bird3"
        },
        20: {
            "title": "🐦 LE COLIBRI",
            "facts": [
                "• Seul oiseau qui peut voler en arrière",
                "• Battement d'ailes: 80 fois/seconde",
                "• Métabolisme le plus rapide",
                "• Dort en état d'hibernation nocturne"
            ],
            "color": (200, 50, 150),
            "image": "bird1"
        }
    }
    
    fact_data = bird_facts.get(score, bird_facts[5])
    
    # Calculer le temps restant
    time_left = 50 - int(elapsed_time)
    
    # Overlay semi-transparent
    overlay = pygame.Surface((WIN_WIDTH, WIN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))  # Noir semi-transparent
    win.blit(overlay, (0, 0))
    
    # Rectangle principal
    rect_w, rect_h = 500, 500
    rect_x = (WIN_WIDTH - rect_w) // 2
    rect_y = (WIN_HEIGHT - rect_h) // 2
    
    # Fond avec bordure colorée
    pygame.draw.rect(win, (40, 40, 50), (rect_x, rect_y, rect_w, rect_h), border_radius=20)
    pygame.draw.rect(win, fact_data["color"], (rect_x, rect_y, rect_w, rect_h), 5, border_radius=20)
    
    # Titre
    font_title = pygame.font.SysFont("comicsans", 36, bold=True)
    title = font_title.render(fact_data["title"], True, fact_data["color"])
    win.blit(title, (rect_x + (rect_w - title.get_width()) // 2, rect_y + 30))
    
    # Sous-titre
    font_subtitle = pygame.font.SysFont("comicsans", 28)
    subtitle = font_subtitle.render(f"🎯 SCORE ATTEINT: {score}", True, (255, 255, 255))
    win.blit(subtitle, (rect_x + (rect_w - subtitle.get_width()) // 2, rect_y + 80))
    
    # Séparateur
    pygame.draw.line(win, fact_data["color"], (rect_x + 50, rect_y + 120), (rect_x + rect_w - 50, rect_y + 120), 3)
    
    # Faits intéressants
    font_fact = pygame.font.SysFont("comicsans", 24)
    y_offset = rect_y + 150
    
    for fact in fact_data["facts"]:
        fact_text = font_fact.render(fact, True, (220, 220, 220))
        win.blit(fact_text, (rect_x + 50, y_offset))
        y_offset += 40
    
    # Illustration d'oiseau (simulée avec texte)
    font_bird = pygame.font.SysFont("comicsans", 100)
    bird_emoji = font_bird.render("🦅", True, fact_data["color"])
    win.blit(bird_emoji, (rect_x + (rect_w - bird_emoji.get_width()) // 2, y_offset + 20))
    
    # Compte à rebours
    font_timer = pygame.font.SysFont("comicsans", 32, bold=True)
    timer_text = font_timer.render(f"Reprise dans: {time_left} secondes", True, (255, 200, 100))
    win.blit(timer_text, (rect_x + (rect_w - timer_text.get_width()) // 2, rect_y + rect_h - 60))
    
    # Message de reprise
    font_resume = pygame.font.SysFont("comicsans", 20)
    resume_text = font_resume.render("La partie reprendra automatiquement...", True, (200, 200, 200))
    win.blit(resume_text, (rect_x + (rect_w - resume_text.get_width()) // 2, rect_y + rect_h - 30))

def draw_stats_bar(win):
    """Dessine la barre de statistiques en bas de l'écran"""
    bar_height = 70
    bar_y = WIN_HEIGHT - bar_height
    
    # Fond de la barre
    bar = pygame.Surface((WIN_WIDTH, bar_height))
    bar.fill((30, 30, 40))  # Fond foncé
    win.blit(bar, (0, bar_y))
    
    # Séparateurs verticaux
    pygame.draw.line(win, (60, 60, 70), (0, bar_y), (WIN_WIDTH, bar_y), 2)
    
    # Diviser l'écran en 7 colonnes pour les 7 stats
    column_width = WIN_WIDTH // 7
    
    # Calculer les valeurs des statistiques
    if stats.total_games > 0:
        success_rate = int((stats.successful_games / stats.total_games) * 100)
    else:
        success_rate = 0
    
    avg_time = stats.get_avg_game_time()
    pipes_per_sec = stats.get_pipes_per_second()
    current_time = stats.get_current_game_time()
    
    # Liste des statistiques avec leurs couleurs
    stats_data = [
        (f"🎯 {stats.current_score}", f"Score actuel", (255, 255, 255)),
        (f"📈 {stats.best_score}", f"Meilleur", (100, 255, 100)),
        (f"✅ {success_rate}%", f"Réussite", (100, 200, 255)),
        (f"⏱️ {current_time}s", f"Temps actuel", (255, 220, 120)),
        (f"🚀 {pipes_per_sec}", f"Pipes/sec", (255, 150, 100)),
        (f"📊 {stats.total_games}", f"Parties", (200, 150, 255)),
        (f"🏆 {stats.today_record}", f"Record jour", (255, 100, 100))
    ]
    
    # Afficher chaque statistique dans sa colonne
    for i, (value, label, color) in enumerate(stats_data):
        col_x = i * column_width
        
        # Valeur principale (plus grande)
        value_text = STATS_FONT.render(value, True, color)
        value_rect = value_text.get_rect(center=(col_x + column_width // 2, bar_y + 25))
        win.blit(value_text, value_rect)
        
        # Label (plus petit)
        label_font = pygame.font.SysFont("comicsans", 16)
        label_text = label_font.render(label, True, (200, 200, 200))
        label_rect = label_text.get_rect(center=(col_x + column_width // 2, bar_y + 50))
        win.blit(label_text, label_rect)
        
        # Séparateur vertical entre colonnes
        if i < 6:  # Pas de séparateur après la dernière colonne
            sep_x = col_x + column_width
            pygame.draw.line(win, (60, 60, 70), (sep_x, bar_y + 10), (sep_x, bar_y + bar_height - 10), 1)

def blitRotateCenter(surf, image, topleft, angle):
    rotated = pygame.transform.rotate(image, angle)
    new_rect = rotated.get_rect(center=image.get_rect(topleft=topleft).center)
    surf.blit(rotated, new_rect.topleft)

def draw_window(win, birds, pipes, base, score, gen, pipe_ind, is_paused=False, pause_elapsed=0, pause_score=0):
    if gen == 0:
        gen = 1
    win.blit(bg_img, (0,0))

    for pipe in pipes:
        pipe.draw(win)

    base.draw(win)
    for bird in birds:
        if DRAW_LINES:
            try:
                pygame.draw.line(win, (255,0,0), (bird.x+bird.img.get_width()/2, bird.y + bird.img.get_height()/2), (pipes[pipe_ind].x + pipes[pipe_ind].PIPE_TOP.get_width()/2, pipes[pipe_ind].height), 5)
                pygame.draw.line(win, (255,0,0), (bird.x+bird.img.get_width()/2, bird.y + bird.img.get_height()/2), (pipes[pipe_ind].x + pipes[pipe_ind].PIPE_BOTTOM.get_width()/2, pipes[pipe_ind].bottom), 5)
            except:
                pass
        bird.draw(win)

    # Afficher le score actuel en haut
    score_label = STAT_FONT.render("Score: " + str(score),1,(255,255,255))
    win.blit(score_label, (WIN_WIDTH - score_label.get_width() - 15, 10))

    # Afficher les générations (en mode entraînement)
    if gen > 1:
        gen_label = STAT_FONT.render("Gen: " + str(gen-1),1,(255,255,255))
        win.blit(gen_label, (10, 10))

    # Afficher le nombre d'oiseaux vivants (en mode entraînement)
    if len(birds) > 0 and not birds[0].is_human:
        alive_label = STAT_FONT.render("Alive: " + str(len(birds)),1,(255,255,255))
        win.blit(alive_label, (10, 50))

    # Afficher la barre de statistiques en bas
    draw_stats_bar(win)
    
    # Si en pause, afficher l'affiche par-dessus
    if is_paused:
        show_bird_fun_fact(win, pause_score, pause_elapsed)

    pygame.display.update()

def eval_genomes(genomes, config):
    global WIN, gen, stats
    win = WIN
    gen += 1

    nets = []
    ai_birds = []
    ge = []
    for i, (genome_id, genome) in enumerate(genomes):
        genome.fitness = 0
        net = neat.nn.FeedForwardNetwork.create(genome, config)
        nets.append(net)
        bird_id = f"bird{i%3 + 1}"
        ai_birds.append(Bird(230, 350, bird_id))
        ge.append(genome)

    human_bird = Bird(100, 350, "bird1")
    human_bird.is_human = True
    human_alive = True

    base = Base(FLOOR)
    pipes = [Pipe(700)]
    score = 0

    clock = pygame.time.Clock()

    run = True
    while run and (len(ai_birds) > 0 or human_alive):
        clock.tick(30)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                pygame.quit()
                sys.exit()
                break
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and human_alive:
                    human_bird.jump()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if human_alive:
                    human_bird.jump()

        birds = []
        if human_alive:
            birds.append(human_bird)
        birds.extend(ai_birds)

        pipe_ind = 0
        if len(pipes) > 1:
            reference_bird = birds[0]
            if reference_bird.x > pipes[0].x + pipes[0].PIPE_TOP.get_width():
                pipe_ind = 1

        if human_alive:
            human_bird.move()

        for i, ab in enumerate(ai_birds):
            ge[i].fitness += 0.1
            ab.move()
            output = nets[i].activate((ab.y, abs(ab.y - pipes[pipe_ind].height), abs(ab.y - pipes[pipe_ind].bottom)))
            if output[0] > 0.5:
                ab.jump()

        base.move()

        rem = []
        add_pipe = False
        for pipe in pipes:
            pipe.move()

            if human_alive and pipe.collide(human_bird):
                human_alive = False

            for i in range(len(ai_birds) - 1, -1, -1):
                if pipe.collide(ai_birds[i]):
                    ge[i].fitness -= 1
                    nets.pop(i)
                    ge.pop(i)
                    ai_birds.pop(i)

            if pipe.x + pipe.PIPE_TOP.get_width() < 0:
                rem.append(pipe)

            for b in birds:
                if not pipe.passed and pipe.x < b.x:
                    pipe.passed = True
                    add_pipe = True
                    break

        if add_pipe:
            score += 1
            stats.current_score = score  # Mettre à jour le score actuel
            for genome in ge:
                genome.fitness += 5
            pipes.append(Pipe(WIN_WIDTH))

        for r in rem:
            pipes.remove(r)

        if human_alive and (human_bird.y + human_bird.img.get_height() - 10 >= FLOOR or human_bird.y < -50):
            human_alive = False

        for i in range(len(ai_birds) - 1, -1, -1):
            b = ai_birds[i]
            if b.y + b.img.get_height() - 10 >= FLOOR or b.y < -50:
                nets.pop(i)
                ge.pop(i)
                ai_birds.pop(i)

        birds = []
        if human_alive:
            birds.append(human_bird)
        birds.extend(ai_birds)

        draw_window(WIN, birds, pipes, base, score, gen, pipe_ind)

def play_game(config_file, num_ai_birds=2):
    """ MODIFIÉ : PAUSE de 50 secondes aux scores 5/10/15/20 avec informations sur les oiseaux"""
    global WIN, gen, stats
    gen = 0
    
    # Démarrer une nouvelle partie
    stats.start_game()
    
    config = neat.config.Config(neat.DefaultGenome, neat.DefaultReproduction,
                                neat.DefaultSpeciesSet, neat.DefaultStagnation,
                                config_file)
    
    best_net = None
    try:
        best_net = pickle.load(open("best.pickle", "rb"))
        print("Loaded pre-trained AI from best.pickle")
    except:
        print("No pre-trained AI found. Creating new random AI networks.")

    ai_birds = []
    ai_nets = []
    for i in range(num_ai_birds):
        bird_id = f"bird{i+2}"
        if best_net:
            ai_nets.append(best_net)
        else:
            genome = neat.DefaultGenome(0)
            net = neat.nn.FeedForwardNetwork.create(genome, config)
            ai_nets.append(net)
        ai_birds.append(Bird(230 + i * 60, 350, bird_id))

    human_bird = Bird(100, 350, "bird1")
    human_bird.is_human = True
    human_alive = True
    
    base = Base(FLOOR)
    pipes = [Pipe(700)]
    score = 0
    
    # Mettre à jour le score actuel
    stats.current_score = score
    
    # Variables pour la pause
    is_paused = False
    pause_start_time = 0
    pause_score = 0
    
    clock = pygame.time.Clock()
    
    run = True
    while run and (len(ai_birds) > 0 or human_alive):
        clock.tick(30)
        
        # Gestion de la pause de 50 secondes
        if is_paused:
            current_time = time.time()
            elapsed_pause = current_time - pause_start_time
            
            # Vérifier si 50 secondes se sont écoulées
            if elapsed_pause >= 50:
                is_paused = False
                pause_start_time = 0
                pause_score = 0
                print(f"✅ Pause terminée après 50 secondes. Reprise de la partie...")
                # Attendre un peu avant de reprendre
                pygame.time.wait(500)
                continue
            
            # Afficher le jeu normalement AVEC l'affiche par-dessus
            birds = []
            if human_alive:
                birds.append(human_bird)
            birds.extend(ai_birds)
            
            pipe_ind = 0
            if len(pipes) > 1:
                reference_bird = birds[0]
                if reference_bird.x > pipes[0].x + pipes[0].PIPE_TOP.get_width():
                    pipe_ind = 1
            
            # Dessiner la fenêtre normale avec l'affiche par-dessus
            draw_window(WIN, birds, pipes, base, score, gen, pipe_ind, 
                       is_paused=True, pause_elapsed=elapsed_pause, pause_score=pause_score)
            
            # Vérifier les événements pendant la pause
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    run = False
                    stats.end_game(score, success=score > 0)
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:  # Échap pour quitter pendant la pause
                        run = False
                        stats.end_game(score, success=score > 0)
                    # Option: sauter la pause avec ESPACE
                    if event.key == pygame.K_SPACE:
                        is_paused = False
                        pause_start_time = 0
                        pause_score = 0
                        print("⏩ Pause sautée avec ESPACE")
            
            continue  # Skip le reste de la boucle pendant la pause
        
        # Gestion normale des événements (non en pause)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
                stats.end_game(score, success=score > 0)
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and human_alive:
                    human_bird.jump()
                if event.key == pygame.K_UP and human_alive:
                    human_bird.jump()
                if event.key == pygame.K_ESCAPE:  # Échap pour quitter
                    run = False
                    stats.end_game(score, success=score > 0)

        birds = []
        if human_alive:
            birds.append(human_bird)
        birds.extend(ai_birds)

        pipe_ind = 0
        if len(pipes) > 1:
            reference_bird = birds[0]
            if reference_bird.x > pipes[0].x + pipes[0].PIPE_TOP.get_width():
                pipe_ind = 1

        if human_alive:
            human_bird.move()

        for i, ab in enumerate(ai_birds):
            ab.move()
            output = ai_nets[i].activate((ab.y, abs(ab.y - pipes[pipe_ind].height), abs(ab.y - pipes[pipe_ind].bottom)))
            if output[0] > 0.5:
                ab.jump()

        base.move()

        rem = []
        add_pipe = False
        for pipe in pipes:
            pipe.move()

            if human_alive and pipe.collide(human_bird):
                human_alive = False

            for i in range(len(ai_birds) - 1, -1, -1):
                if pipe.collide(ai_birds[i]):
                    ai_birds.pop(i)

            if pipe.x + pipe.PIPE_TOP.get_width() < 0:
                rem.append(pipe)

            for b in birds:
                if not pipe.passed and pipe.x < b.x:
                    pipe.passed = True
                    add_pipe = True
                    break

        if add_pipe:
            score += 1
            stats.current_score = score  # Mettre à jour le score actuel
            pipes.append(Pipe(WIN_WIDTH))
            
            # VÉRIFIER LES SCORES 5, 10, 15, 20 POUR LA PAUSE
            if score in [5, 10, 15, 20]:
                is_paused = True
                pause_start_time = time.time()
                pause_score = score
                print(f"⏸️  PAUSE ACTIVÉE au score {score} pour 50 secondes")

        for r in rem:
            pipes.remove(r)

        if human_alive and (human_bird.y + human_bird.img.get_height() - 10 >= FLOOR or human_bird.y < -50):
            human_alive = False

        for i in range(len(ai_birds) - 1, -1, -1):
            b = ai_birds[i]
            if b.y + b.img.get_height() - 10 >= FLOOR or b.y < -50:
                ai_birds.pop(i)

        birds = []
        if human_alive:
            birds.append(human_bird)
        birds.extend(ai_birds)

        draw_window(WIN, birds, pipes, base, score, gen, pipe_ind)

        if not human_alive and len(ai_birds) == 0:
            end_label = END_FONT.render("Game Over! Final Score: " + str(score), 1, (255, 0, 0))
            WIN.blit(end_label, (WIN_WIDTH/2 - end_label.get_width()/2, WIN_HEIGHT/2))
            pygame.display.update()
            pygame.time.wait(2000)
            
            # Enregistrer les statistiques de la partie
            stats.end_game(score, success=score > 0)
            print(f"📊 Statistiques mises à jour!")
            print(f"  - Meilleur score: {stats.best_score}")
            print(f"  - Taux réussite: {stats.success_rate}%")
            print(f"  - Temps moyen: {stats.get_avg_game_time()}")
            print(f"  - Pipes/sec: {stats.get_pipes_per_second()}")
            print(f"  - Parties jouées: {stats.total_games}")
            print(f"  - Record du jour: {stats.today_record}")
            
            run = False

    pygame.quit()

def run(config_file):
    config = neat.config.Config(neat.DefaultGenome, neat.DefaultReproduction,
                                neat.DefaultSpeciesSet, neat.DefaultStagnation,
                                config_file)

    p = neat.Population(config)
    p.add_reporter(neat.StdOutReporter(True))
    stats_neat = neat.StatisticsReporter()
    p.add_reporter(stats_neat)

    winner = p.run(eval_genomes, 50)
    print('\nBest genome:\n{!s}'.format(winner))

if __name__ == '__main__':
    import sys
    local_dir = os.path.dirname(__file__)
    config_path = os.path.join(local_dir, 'config-feedforward.txt')
    
    if '--play' in sys.argv:
        print("🎮 Starting Play Mode: bird1 (you) vs bird2, bird3 (AI)!")
        print("Controls: SPACE/↑ to jump | ESC: Quitter")
        print("⏸️  Pauses automatiques de 50 secondes aux scores: 5, 10, 15, 20")
        print("⏩ ESPACE pendant la pause: sauter la pause")
        print("🎵 Musique: music.mp3 (optionnel)")
        print("📊 Statistiques: barre en bas avec toutes les infos")
        print("💾 Les statistiques sont sauvegardées dans flappy_stats.json")
        play_game(config_path, num_ai_birds=2)
    else:
        print("Starting Training Mode: NEAT is training AI birds...")
        run(config_path)