from constants import COLOUR_NEST, COLOUR_GRID, COLOUR_FOOD, COLOUR_NEST_2, COLOUR_ROCK, COLOUR_GRASS, COLOUR_EMPTY
import pygame
import random
from constants import GRID_SIZE

# Creating the enviroment class
class Environment:
    def __init__(self, width, height):
        # declaring the self variables and states
        self.width = width
        self.height = height
        self.grid = [[0 for _ in range(width)] for _ in range(height)]
        self.pheromones_red = [[0 for _ in range(width)] for _ in range(height)]
        self.pheromones_blue = [[0 for _ in range(width)] for _ in range(height)]
        self.food_positions = {}
        self.nest_position = (width // 2, height // 2)
        self.claimed_food = set()
        self.found_food = set()
        self.depleted_food = set()
        self.red_nest_position = (width - 5, height - 5)
        self.blue_nest_position = (5, 5)
        self.red_colony_food = 0
        self.blue_colony_food = 0
        self.ants = []

        # place the nests
        self.grid[self.red_nest_position[1]][self.red_nest_position[0]] = 2
        self.grid[self.blue_nest_position[1]][self.blue_nest_position[0]] = 2

        # Place random food resources
        for _ in range(49):
            x, y = random.randint(0, width - 1), random.randint(0, height - 1)
            while self.grid[y][x] != 0:
                x, y = random.randint(0, width - 1), random.randint(0, height - 1)
            self.grid[y][x] = 1
            self.food_positions[(x, y)] = 3

        # Place random rocks
        for _ in range(100):
            x, y = random.randint(0, width - 1), random.randint(0, height - 1)
            while self.grid[y][x] != 0:
                x, y = random.randint(0, width - 1), random.randint(0, height - 1)
            self.grid[y][x] = 3

    # Function to control the rate that the pheremones decay
    def decay_pheromones(self):
        for y in range(self.height):
            for x in range(self.width):
                if self.pheromones_red[y][x] > 0:
                    self.pheromones_red[y][x] -= 0.003 # decay rate
                if self.pheromones_blue[y][x] > 0:
                    self.pheromones_blue[y][x] -= 0.003 # decay rate

    # Checks if all the food on the map has been collected
    def all_food_collected(self):
        return len(self.food_positions) == 0

    # Drawing the game area
    def draw(self, screen):
        font = pygame.font.SysFont(None, 24)
        for y in range(self.height):
            for x in range(self.width):
                rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
                pygame.draw.rect(screen, COLOUR_GRASS, rect)

                # making grid
                if self.grid[y][x] == 3:
                    pygame.draw.rect(screen, COLOUR_ROCK, rect)

                # pheromones for the read pink team, used to be red
                if self.pheromones_red[y][x] > 0:
                    intensity = min(255, int(self.pheromones_red[y][x] * 50))
                    s = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
                    s.fill((255, 0, 0, intensity))
                    screen.blit(s, rect.topleft)

                # pheromones for the blue team
                if self.pheromones_blue[y][x] > 0:
                    intensity = min(255, int(self.pheromones_blue[y][x] * 50))
                    s = pygame.Surface((GRID_SIZE, GRID_SIZE), pygame.SRCALPHA)
                    s.fill((0, 0, 255, intensity))
                    screen.blit(s, rect.topleft)

                # creates the food and sets the status
                if (x, y) in self.food_positions:
                    food_status = self.food_positions[(x, y)]
                    pygame.draw.rect(screen, COLOUR_FOOD, rect)
                    text = font.render(str(food_status), True, (255, 255, 255))
                    text_rect = text.get_rect(center=(x * GRID_SIZE + GRID_SIZE // 2, y * GRID_SIZE + GRID_SIZE // 2))
                    screen.blit(text, text_rect)

                pygame.draw.rect(screen, COLOUR_GRID, rect, 1)
        # drawing nest 1
        pygame.draw.rect(screen, COLOUR_NEST, pygame.Rect(self.red_nest_position[0] * GRID_SIZE,
                                                         self.red_nest_position[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE))
        # drawing nest 2
        pygame.draw.rect(screen, COLOUR_NEST_2, pygame.Rect(self.blue_nest_position[0] * GRID_SIZE,
                                                           self.blue_nest_position[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE))


