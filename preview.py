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
# low kick's power depends on weight in modern games, so use its Gen 1 power instead
move_data["low-kick"]["power"] = 50


# loop to capitalize names
for entry in pokedex.values():
    entry["name"] = entry["name"].capitalize()

# get list of types
pktype = []
for entry in pokedex.values():
    for type_name in entry["types"]:
        if type_name not in pktype:
            pktype.append(type_name)

# load each type's badge, scaled 3x (96x32 becomes 288x96)
type_icons = {}
for type_name in pktype:
    icon = pygame.image.load(f"types/{type_name}.png")
    icon = pygame.transform.scale(icon, (icon.get_width() * 3, icon.get_height() * 3))
    type_icons[type_name] = icon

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


# show tap to continue and then wait until tap
def wait_for_tap():
    hint_image = move_font.render("Tap to continue", True, "gray")
    window.blit(hint_image, hint_image.get_rect(centerx=480, bottom=696))
    pygame.display.flip()

    # clear old taps so screen doesn't skip ahead
    pygame.event.clear()
    while True:
        for event in pygame.event.get():
            # closing window still quits
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            # a tap: stop waiting
            if event.type == pygame.MOUSEBUTTONDOWN:
                return
        pygame.time.wait(30)


# spin through badges until tapped, then return the type it stopped on
def spin_types(player):
    pygame.event.clear()
    while True:
        # pick a random type
        shown = random.choice(pktype)

        # draw spinning screen
        window.fill("black")
        prompt_image = stat_font.render(f"Player {player} - tap to stop", True, "white")
        window.blit(prompt_image, prompt_image.get_rect(centerx=480, centery=250))
        window.blit(type_icons[shown], type_icons[shown].get_rect(centerx=480, centery=360))
        pygame.display.flip()

        # tap stops spin - quit to close
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type == pygame.MOUSEBUTTONDOWN:
                return shown
        pygame.time.wait(80)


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

# one attack: attacker uses move_name on defender
# returns up to 2 lines of text for the message box (and prints them in the terminal)
def use_move(attacker, defender, move_name):
    move = move_data[move_name]
    nice_name = move_name.replace("-", " ").title()
    used = f"{attacker['name']} used {nice_name}!"

    # one-hit KO moves (Guillotine, Horn Drill)
    if move_name == "guillotine" or move_name == "horn-drill":
        # a type with no effect still blocks it (Normal vs Ghost)
        if effectiveness(move["type"], defender["types"]) == 0:
            result = f"It doesn't affect {defender['name']}..."
        # fails if the defender is a higher level
        elif defender["level"] > attacker["level"]:
            result = "But it failed!"
        # accuracy goes up with the level gap
        elif random.randint(1, 100) > 30 + attacker["level"] - defender["level"]:
            result = "But it missed!"
        else:
            defender["hp"] = 0
            result = "It's a one-hit KO!"
        print(used, result)
        return [used, result]

    # accuracy check: roll 1-100, the move misses if the roll is higher than its accuracy
    # accuracy None means the move never misses (Swift, Struggle)
    if move["accuracy"] is not None:
        roll = random.randint(1, 100)
        if roll > move["accuracy"]:
            print(used, "But it missed!")
            return [used, "But it missed!"]    # stop here, a miss does no damage

    if move["power"] is None:
        # set-damage moves: no formula, but a type with no effect still blocks them
        if effectiveness(move["type"], defender["types"]) == 0:
            result = f"It doesn't affect {defender['name']}..."
            print(used, result)
            return [used, result]
        if move_name == "sonic-boom":
            damage = 20
        elif move_name == "dragon-rage":
            damage = 40
        elif move_name == "seismic-toss" or move_name == "night-shade":
            damage = attacker["level"]
        elif move_name == "super-fang":
            damage = max(defender["hp"] // 2, 1)
        else:
            damage = 0
    else:
        # physical moves use attack vs defense, special moves use sp_attack vs sp_defense
        if move["damage_class"] == "physical":
            a = attacker["attack"]
            d = defender["defense"]
        else:
            a = attacker["sp_attack"]
            d = defender["sp_defense"]

        # damage formula (STAB, type effectiveness, crits and random come later: 5b-5e)
        damage = ((2 * attacker["level"] / 5 + 2) * move["power"] * a / d) / 50 + 2
        damage = int(damage)    # round down, like the games

    # take the damage off the defender's hp (never below 0)
    defender["hp"] = max(defender["hp"] - damage, 0)
    result = f"{defender['name']} took {damage} damage."
    print(used, result, defender["hp"], "HP left")
    return [used, result]


# ---------------- battle screen (layout) ----------------
# colors that read well on black
DIM = (110, 110, 110)        # inactive buttons and labels
HP_GREEN = (64, 216, 96)
HP_YELLOW = (248, 208, 48)
HP_RED = (240, 72, 72)


# draw one side of the battle screen: label, sprite, name, badges, hp, move buttons
# selected = number of the move to highlight (0-3), or None for no highlight
# returns a list of the move buttons' rectangles, in the same order as fighter["moves"]
def draw_battle_side(fighter, player, centerx, active, selected):
    # "Player 1" label: white if it's this player's turn to pick, gray if not
    label_color = "white" if active else DIM
    player_image = stat_font.render(f"Player {player}", True, label_color)
    window.blit(player_image, player_image.get_rect(centerx=centerx, top=16))

    # sprite, scaled 2x (pixel style, no smoothing)
    sprite = pygame.image.load(f"sprites/{fighter['key']}.png")
    sprite = pygame.transform.scale(sprite, (sprite.get_width() * 2, sprite.get_height() * 2))
    window.blit(sprite, sprite.get_rect(centerx=centerx, top=44))

    # name
    name_image = name_font.render(fighter["name"], True, "white")
    window.blit(name_image, name_image.get_rect(centerx=centerx, top=244))

    # type badges side by side, 2x size (192x64)
    badges = []
    for type_name in fighter["types"]:
        badges.append(pygame.transform.scale(type_icons[type_name], (192, 64)))
    gap = 8
    total = len(badges) * 192 + (len(badges) - 1) * gap
    x = centerx - total // 2
    for badge in badges:
        window.blit(badge, (x, 290))
        x = x + 192 + gap

    # hp bar: white frame, colored fill (green over half, yellow over a fifth, red below)
    hp = max(fighter["hp"], 0)
    fraction = hp / fighter["max_hp"]
    if fraction > 0.5:
        bar_color = HP_GREEN
    elif fraction > 0.2:
        bar_color = HP_YELLOW
    else:
        bar_color = HP_RED
    bar = pygame.Rect(centerx - 150, 366, 300, 16)
    pygame.draw.rect(window, "white", bar, 2)
    fill_width = int((bar.width - 6) * fraction)
    if fill_width > 0:
        pygame.draw.rect(window, bar_color, (bar.x + 3, bar.y + 3, fill_width, bar.height - 6))

    # level and hp as text too, so the bar color isn't the only clue
    hp_text = f"Lv {fighter['level']}   HP {hp}/{fighter['max_hp']}"
    hp_image = stat_font.render(hp_text, True, "white")
    window.blit(hp_image, hp_image.get_rect(centerx=centerx, top=388))

    # move buttons: white outline when it's this player's turn, gray when not
    # the selected move is filled in white with black text
    buttons = []
    for n, move in enumerate(fighter["moves"]):
        rect = pygame.Rect(centerx - 150, 422 + n * 40, 300, 34)
        if active and n == selected:
            pygame.draw.rect(window, "white", rect)
            text_color = "black"
        else:
            text_color = "white" if active else DIM
            pygame.draw.rect(window, text_color, rect, 2)
        move_name = move.replace("-", " ").title()
        move_image = move_font.render(move_name, True, text_color)
        window.blit(move_image, move_image.get_rect(center=rect.center))
        buttons.append(rect)
    return buttons


# draw the whole battle screen
#   active = 1 or 2 for whose turn it is to pick a move, 0 if nobody is picking
#   message = text for the box at the bottom, use \n for a second (or third) line
#   selected = number of the active player's highlighted move (0-3), or leave it out
# returns the move buttons of the active player (empty list if active is 0)
def draw_battle_screen(player1, player2, active, message, selected=None):
    window.fill("black")
    buttons1 = draw_battle_side(player1, 1, 240, active == 1, selected)
    buttons2 = draw_battle_side(player2, 2, 720, active == 2, selected)

    # VS between the sprites
    vs_image = name_font.render("VS", True, "white")
    window.blit(vs_image, vs_image.get_rect(centerx=480, centery=140))

    # message box along the bottom
    box = pygame.Rect(30, 588, 900, 116)
    pygame.draw.rect(window, "white", box, 2)
    for n, line in enumerate(message.split("\n")[:3]):
        line_image = stat_font.render(line, True, "white")
        window.blit(line_image, (box.x + 24, box.y + 16 + n * 32))

    pygame.display.flip()

    if active == 1:
        return buttons1
    if active == 2:
        return buttons2
    return []


# play one round: both players' picked moves are used, faster one first
# returns the winning player's number (1 or 2), or 0 if both are still standing
def play_round(move1, move2):
    # who goes first: higher move priority (Quick Attack), then higher speed, then a coin flip
    priority1 = move_data[move1]["priority"]
    priority2 = move_data[move2]["priority"]
    if priority1 != priority2:
        player1_first = priority1 > priority2
    elif player1["speed"] != player2["speed"]:
        player1_first = player1["speed"] > player2["speed"]
    else:
        player1_first = random.choice([True, False])

    # each entry: attacker, defender, their move, attacker's player number
    if player1_first:
        order = [(player1, player2, move1, 1), (player2, player1, move2, 2)]
    else:
        order = [(player2, player1, move2, 2), (player1, player2, move1, 1)]

    for attacker, defender, move_name, number in order:
        lines = use_move(attacker, defender, move_name)
        # nobody is picking (active 0), show what happened, wait for a tap
        draw_battle_screen(player1, player2, 0, "\n".join(lines))
        wait_for_tap()
        # defender fainted: the attacker's player wins, the other attack doesn't happen
        if defender["hp"] == 0:
            return number
    return 0


# turn keeps track of where we are:
# 0 = start screen, 1 = player 1 rolls, 2 = player 2 rolls,
# 3 = player 1 picks a move, 4 = player 2 picks a move
turn = 0

# each player's pokemon gets saved here after they roll
player1 = None
player2 = None

# battle: which move button is highlighted (None = nothing yet), and player 1's locked-in move
selected = None
player1_move = None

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

                # spin the type badges until the player taps
                rolled_type = spin_types(turn)

                # get pokemon of matching type
                matches = []
                for key in pokedex:
                    if rolled_type in pokedex[key]["types"]:
                        matches.append(key)

                # show what class they rolled
                window.fill("black")
                rolled_image = stat_font.render(f"Player {turn} rolled", True, "white")
                window.blit(rolled_image, rolled_image.get_rect(centerx=480, centery=250))
                window.blit(type_icons[rolled_type], type_icons[rolled_type].get_rect(centerx=480, centery=360))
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
                    # player 1 is done: show their pokemon until tapped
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
                    # player 2 is done: show their pokemon until tapped
                    player2 = fighter
                    pygame.display.flip()
                    wait_for_tap()

                    # both cards side by side until tapped
                    window.fill("black")
                    draw_small_card(player1, 1, 240)
                    draw_small_card(player2, 2, 720)
                    vs_image = name_font.render("VS", True, "white")
                    window.blit(vs_image, vs_image.get_rect(centerx=480, centery=200))
                    pygame.display.flip()
                    wait_for_tap()

                    # battle screen: player 1 picks first
                    # (tapping a move doesn't do anything yet - that's the next step)
                    buttons = draw_battle_screen(player1, player2, 1, "Player 1 - pick a move")
                    turn = 3

                # ignore any taps made while the screen was waiting
                pygame.event.clear(pygame.MOUSEBUTTONDOWN)

            # turn 3 or 4: player 1 or player 2 is picking a move
            elif turn == 3 or turn == 4:
                # whose turn is it to pick?
                if turn == 3:
                    picker = player1
                    number = 1
                else:
                    picker = player2
                    number = 2

                for n, rect in enumerate(buttons):
                    if rect.collidepoint(event.pos):
                        if n != selected:
                            # first tap: highlight this move and ask to confirm
                            selected = n
                            move_name = picker["moves"][n].replace("-", " ").title()
                            buttons = draw_battle_screen(player1, player2, number, f"Player {number} - tap {move_name} again to confirm", selected)

                        elif turn == 3:
                            # player 1 tapped the same move twice: lock it in, player 2's turn
                            player1_move = picker["moves"][n]
                            selected = None
                            buttons = draw_battle_screen(player1, player2, 2, "Player 2 - pick a move")
                            turn = 4

                        else:
                            # player 2 locked in too: play the round
                            player2_move = picker["moves"][n]
                            selected = None
                            winner = play_round(player1_move, player2_move)

                            if winner == 0:
                                # both still standing: next round, player 1 picks again
                                buttons = draw_battle_screen(player1, player2, 1, "Player 1 - pick a move")
                                turn = 3
                            else:
                                # someone fainted: winner screen, then back to the title
                                if winner == 1:
                                    champ = player1
                                    loser = player2
                                else:
                                    champ = player2
                                    loser = player1
                                draw_battle_screen(player1, player2, 0, f"{loser['name']} fainted!\nPlayer {winner} wins with {champ['name']}!")
                                wait_for_tap()

                                window.fill("black")
                                window.blit(title_image, title_rect)
                                window.blit(start_image, start_image.get_rect(centerx=480, centery=400))
                                pygame.display.flip()
                                turn = 0
                        break

                # ignore any taps made while the attacks were playing
                pygame.event.clear(pygame.MOUSEBUTTONDOWN)

    pygame.time.wait(30)
pygame.quit()
