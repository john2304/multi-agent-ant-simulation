import pygame
from constants import WINDOW_WIDTH, WINDOW_HEIGHT, COLOUR_EMPTY
from enviroment import Environment
from agents import ScoutAnt, WarriorAnt, WorkerAnt

# the run point of the whole game
def main():
    # initializing the game
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Ant Farm Simulation")
    clock = pygame.time.Clock()
    # enviroment measurments
    env = Environment(30, 20)

    ants = []

    # add ants for the red/pink colony, scout and warrior
    scout_red = ScoutAnt(env.red_nest_position[0], env.red_nest_position[1], "scout_red", env)
    warrior_red = WarriorAnt(env.red_nest_position[0], env.red_nest_position[1], "warrior_red", env, scout_red)
    ants.append(scout_red)
    ants.append(warrior_red)

    # creating the worker ants for the red/pink team
    for i in range(3):
        worker_red = WorkerAnt(env.red_nest_position[0], env.red_nest_position[1], "worker_red", env, i)
        ants.append(worker_red)

    # add ants for the blue colony
    scout_blue = ScoutAnt(env.blue_nest_position[0], env.blue_nest_position[1], "scout_blue", env)
    warrior_blue = WarriorAnt(env.blue_nest_position[0], env.blue_nest_position[1], "warrior_blue", env, scout_blue)
    ants.append(scout_blue)
    ants.append(warrior_blue)

    # adding worker ants for the blue team
    for i in range(3):
        worker_blue = WorkerAnt(env.blue_nest_position[0], env.blue_nest_position[1], "worker_blue", env, i)
        ants.append(worker_blue)

    # checking the game state
    running = True
    game_over = False  # Add a flag for game over

    # code to keep the game running and operating properly until it ends
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if not game_over:
            env.decay_pheromones()
            # making the ants do their thing
            for ant in ants:
                ant.act()

            # Check if all food has been collected
            if env.all_food_collected():
                print("All food collected!")  # debugging print
                game_over = True
                # Determine the winner
                if env.red_colony_food > env.blue_colony_food:
                    winner = "Pink Colony"
                elif env.blue_colony_food > env.red_colony_food:
                    winner = "Blue Colony"
                else:
                    winner = "It's a tie!"

                # print debug information
                print(f"Winner: {winner}")  # debugging print
                print(f"Pink Colony Score: {env.red_colony_food}")
                print(f"Blue Colony Score: {env.blue_colony_food}")

            # draws the screen and deals with all the ants
            screen.fill(COLOUR_EMPTY)
            env.draw(screen)
            for ant in ants:
                ant.draw(screen)

            # displays the colony scores at the top of the screen
            font = pygame.font.SysFont(None, 36)
            red_text = font.render(f"Pink Colony: Food={env.red_colony_food}", True, (228, 126, 230))
            blue_text = font.render(f"Blue Colony: Food={env.blue_colony_food}", True, (0, 0, 255))
            screen.blit(red_text, (10, 10))
            screen.blit(blue_text, (10, 50))

            pygame.display.flip()
            clock.tick(7)
        else:
            # keep displaying the winner screen until the user closes the game
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

    pygame.quit()


if __name__ == "__main__":
    main()
