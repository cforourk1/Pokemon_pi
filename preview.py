import json
import random
import pygame
from type_chart import effectiveness
from PIL import Image



pygame.init()
window = pygame.display.set_mode((960, 720))
name_font = pygame.font.Font("fonts/pixel.ttf", 36)
stat_font = pygame.font.Font("fonts/pixel.ttf", 24)
move_font = pygame.font.Font("fonts/pixel.ttf", 22)

# splash screen while sprites load
window.fill("black")
title_image = name_font.render("Pokemon Pi", True, "white")
title_rect = title_image.get_rect(centerx=480, centery=320)
window.blit(title_image, title_rect)
status_image = stat_font.render("Loading...", True, "white")
window.blit(status_image, status_image.get_rect(centerx=480, centery=400))
pygame.display.flip()
with open("pokedex.json") as f:
    pokedex = json.load(f)
with open("moves.json") as f:
    move_data = json.load(f)
move_data["struggle"] = {"power": 50, "accuracy": None, "type": "normal", "damage_class": "physical", "priority": 0, "min_hits": None, "max_hits": None, "drain": 0, "crit_rate": 0}   


# loop to capitalize names
for entry in pokedex.values():
    entry["name"] = entry["name"].capitalize()

# get list of types
pktype = []
for entry in pokedex.values():
    for type_name in entry["types"]:
        if type_name not in pktype:
            pktype.append(type_name)

# load all 151 sprites into a list of surfaces
surfaces = []
for number in range(1, 152):
    # black background, open sprite, resize to fit
    canvas = Image.new("RGB", (960, 720), "black")
    sprite = Image.open(f"sprites/{number}.png").convert("RGBA")
    sprite = sprite.resize((sprite.width * 4, sprite.height * 4), Image.NEAREST)

    # center sprite
    x = (canvas.width - sprite.width) // 2
    y = 0
    canvas.paste(sprite, (x, y), sprite)

    # convert pillow canvas to a pygame surface
    surface = pygame.image.frombytes(canvas.tobytes(), canvas.size, "RGB")
    surfaces.append(surface)

# wait for some milliseconds, but keep the window responding
def pause(ms):
    end = pygame.time.get_ticks() + ms
    while pygame.time.get_ticks() < end:
        pygame.event.pump()
        pygame.time.wait(30)
#show tap to continue and then wait until tap 
def wait_for_tap():
    hint_image = move_font.render("Tap to continue", True, "gray")
    window.blit(hint_image, hint_image.get_rect(centerx=480, bottom=750))
    pygame.display.flip()

# clear  old taps so screen doesn't skip ahead
    pygame.event.clear()
    while True:
        for event in pygame.event.get():
    #closing window stil quits
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
    # a tap: stop waiting 
            if event.type == pygame.MOUSEBUTTONDOWN:
                return
        pygame.time.wait(30)
# draw a smaller pokemon card on one half of the screen
# centerx is the middle of that half: 240 for the left, 720 for the right
def draw_small_card(fighter, player, centerx):
    # which player this card belongs to
    player_image = stat_font.render(f"Player {player}", True, "white")
    window.blit(player_image, player_image.get_rect(centerx=centerx, top=20))

    # sprite, scaled 3x so two fit side by side
    sprite = pygame.image.load(f"sprites/{fighter['key']}.png")
    sprite = pygame.transform.scale(sprite, (sprite.get_width() * 3, sprite.get_height() * 3))
    window.blit(sprite, sprite.get_rect(centerx=centerx, top=50))

    # name
    name_image = name_font.render(fighter["name"], True, "white")
    window.blit(name_image, name_image.get_rect(centerx=centerx, top=350))

    # type
    type_text = " / ".join(fighter["types"]).title()
    type_image = stat_font.render(type_text, True, "white")
    window.blit(type_image, type_image.get_rect(centerx=centerx, top=395))

    # level, hp, power
    stats = f"Lv {fighter['level']}   HP {fighter['hp']}   PWR {fighter['power']}"
    stats_image = stat_font.render(stats, True, "white")
    window.blit(stats_image, stats_image.get_rect(centerx=centerx, top=428))

    # moveset heading
    heading_image = stat_font.render("Moveset", True, "white")
    window.blit(heading_image, heading_image.get_rect(centerx=centerx, top=480))

    # turn each move into a picture of its text
    move_images = []
    for move in fighter["moves"]:
        move_name = move.replace("-", " ").title()
        move_images.append(move_font.render(move_name, True, "white"))

    # find the widest move so the list can be centered on this half
    widest = 0
    for image in move_images:
        if image.get_width() > widest:
            widest = image.get_width()
    list_left = centerx - (widest + 20) // 2

    # draw each move with a small square bullet in front
    for n, image in enumerate(move_images):
        top = 515 + n * 30
        pygame.draw.rect(window, "white", (list_left, top + 8, 6, 6))
        window.blit(image, (list_left + 20, top))

# one attack: attacker uses a random move on defender
def use_move(attacker, defender):
    # pick one of the attacker's moves and look up its data in moves.json
    move_name = random.choice(attacker["moves"])
    move = move_data[move_name]
    print(f"{attacker['name']} used {move_name}!")

    # accuracy check: roll 1-100, the move misses if the roll is higher than its accuracy
    # accuracy None means the move never misses (Swift, Struggle)
    if move["accuracy"] is not None:
        roll = random.randint(1, 100)
        if roll > move["accuracy"]:
            print("But it missed!")
            return    # stop here, a miss does no damage

    # physical moves use attack vs defense, special moves use sp_attack vs sp_defense
    if move["damage_class"] == "physical":
        a = attacker["attack"]
        d = defender["defense"]
    else:
        a = attacker["sp_attack"]
        d = defender["sp_defense"]

    # damage formula (STAB, type effectiveness, crits and random come later)
    damage = ((2 * attacker["level"] / 5 + 2) * move["power"] * a / d) / 50 + 2
    damage = int(damage)    # round down, like the games

    # take the damage off the defender's hp
    defender["hp"] = defender["hp"] - damage
    print(f"{defender['name']} took {damage} damage. {defender['hp']} HP left.")


# turn keeps track of where we are:
# 0 = start screen, 1 = player 1 rolls, 2 = player 2 rolls, 3 = battle
turn = 0

# each player's pokemon gets saved here after they roll
player1 = None
player2 = None

# loading done, show the start screen
window.fill("black")
window.blit(title_image, title_rect)
start_image = stat_font.render("Tap to battle", True, "white")
window.blit(start_image, start_image.get_rect(centerx=480, centery=400))
pygame.display.flip()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.MOUSEBUTTONDOWN:

            # start screen was tapped: ask player 1 to roll
            if turn == 0:
                turn = 1
                window.fill("black")
                window.blit(title_image, title_rect)
                prompt_image = stat_font.render("Player 1 - tap to roll", True, "white")
                window.blit(prompt_image, prompt_image.get_rect(centerx=480, centery=400))
                pygame.display.flip()

            # player 1 or player 2 tapped: roll for class, then get a pokemon
            elif turn == 1 or turn == 2:

                # roll for class
                rolled_type = random.choice(pktype)

                # get pokemon of matching type
                matches = []
                for key in pokedex:
                    if rolled_type in pokedex[key]["types"]:
                        matches.append(key)

                # show what class they rolled
                window.fill("black")
                rolled_image = stat_font.render(f"Player {turn} rolled", True, "white")
                window.blit(rolled_image, rolled_image.get_rect(centerx=480, centery=300))
                class_image = name_font.render(rolled_type.title(), True, "white")
                window.blit(class_image, class_image.get_rect(centerx=480, centery=360))
                pygame.display.flip()
                pause(2500)

                # pick a random pokemon of that type
                fighter_key = random.choice(matches)
                index = int(fighter_key) - 1
                name = pokedex[fighter_key]["name"]
                hp = pokedex[fighter_key]["hp"]
                power = pokedex[fighter_key]["power"]
                types = pokedex[fighter_key]["types"]
                min_level = pokedex[fighter_key]["min_level"]
                moves = pokedex[fighter_key]["moves"]
                level = random.randint(min_level, 99)

                # moves known at this level, oldest to newest
                known = []
                for m in moves:
                    if m["level"] <= level:
                        known.append(m)
                known.sort(key=lambda m: m["level"])

                # remove duplicates, keep the last four
                names = []
                for m in known:
                    if m["level"] <= level and move_data[m["name"]]["damage_class"] != "status" and m["name"] != "counter":
                        if m["name"] not in names:
                            names.append(m["name"])
                last_four = names[-4:]
                if len(last_four) == 0:
                    last_four = ["struggle"]

                hp_now = (2 * hp * level) // 100 + level + 10
                attack = (2 * pokedex[fighter_key]["attack"] * level) // 100 + 5
                sp_attack = (2 * pokedex[fighter_key]["sp_attack"] * level) // 100 + 5
                defense = (2 * pokedex[fighter_key]["defense"] * level) // 100 + 5
                sp_defense = (2 * pokedex[fighter_key]["sp_defense"] * level) // 100 + 5
                speed = (2 * pokedex[fighter_key]["speed"] * level) // 100 + 5
                print(f"Player {turn} rolled {rolled_type}: {name}", level, hp_now, last_four)

                # sprite
                window.blit(surfaces[index], (0, 0))

                # which player this pokemon belongs to
                player_image = stat_font.render(f"Player {turn}", True, "white")
                window.blit(player_image, (20, 20))

                # name
                name_image = name_font.render(name, True, "white")
                name_rect = name_image.get_rect(centerx=480, top=370)
                window.blit(name_image, name_rect)

                # type
                type_text = " / ".join(types).title()
                type_image = stat_font.render(type_text, True, "white")
                type_rect = type_image.get_rect(centerx=480, top=415)
                window.blit(type_image, type_rect)

                # level, hp, power
                stats = f"Lv {level}   HP {hp_now}   PWR {power}"
                stats_image = stat_font.render(stats, True, "white")
                stats_rect = stats_image.get_rect(centerx=480, top=448)
                window.blit(stats_image, stats_rect)

                # moveset heading
                heading_image = stat_font.render("Moveset", True, "white")
                heading_rect = heading_image.get_rect(centerx=480, top=500)
                window.blit(heading_image, heading_rect)

                # turn each move into a picture of its text
                move_images = []
                for move in last_four:
                    move_name = move.replace("-", " ").title()
                    move_images.append(move_font.render(move_name, True, "white"))

                # find the widest move so the whole list can be centered
                widest = 0
                for image in move_images:
                    if image.get_width() > widest:
                        widest = image.get_width()
                list_left = 480 - (widest + 20) // 2

                # draw each move with a small square bullet in front
                for n, image in enumerate(move_images):
                    top = 535 + n * 30
                    pygame.draw.rect(window, "white", (list_left, top + 8, 6, 6))
                    window.blit(image, (list_left + 20, top))

                # save this player's pokemon for the battle
                fighter = {"key": fighter_key, "name": name, "types": types,
                           "level": level, "hp": hp_now, "max_hp": hp_now,
                           "power": power, "speed": speed,
                           "attack": attack, "sp_attack": sp_attack,
                           "defense": defense, "sp_defense": sp_defense,
                           "moves": last_four}

                if turn == 1:
                    # player 1 is done: show their pokemon for 5 seconds
                    player1 = fighter
                    pygame.display.flip()
                    wait_for_tap()
                    # back to the title screen, ask player 2 to roll
                    window.fill("black")
                    window.blit(title_image, title_rect)
                    prompt_image = stat_font.render("Player 2 - tap to roll", True, "white")
                    window.blit(prompt_image, prompt_image.get_rect(centerx=480, centery=400))
                    pygame.display.flip()
                    turn = 2
                else:
                    # player 2 is done: show their pokemon for 5 seconds
                    player2 = fighter
                    pygame.display.flip()
                    wait_for_tap()

                    # both cards side by side for 5 seconds
                    window.fill("black")
                    draw_small_card(player1, 1, 240)
                    draw_small_card(player2, 2, 720)
                    vs_image = name_font.render("VS", True, "white")
                    window.blit(vs_image, vs_image.get_rect(centerx=480, centery=200))
                    pygame.display.flip()
                    wait_for_tap()

                    # battle placeholder - the real battle goes here later
                    window.fill("black")
                    battle_image = name_font.render("Battle!", True, "white")
                    window.blit(battle_image, battle_image.get_rect(centerx=480, centery=320))
                    versus = f"{player1['name']}  vs  {player2['name']}"
                    versus_image = stat_font.render(versus, True, "white")
                    window.blit(versus_image, versus_image.get_rect(centerx=480, centery=400))
                    pygame.display.flip()
                    # first test attack: player 1 hits player 2 once (prints in the terminal)
                    use_move(player1, player2)
                    turn = 3

                # ignore any taps made while the screen was waiting
                pygame.event.clear(pygame.MOUSEBUTTONDOWN)

            # turn 3 is the battle: tapping does nothing yet

    pygame.time.wait(30)
pygame.quit()
