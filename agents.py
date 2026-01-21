import pygame
import random
from constants import GRID_SIZE, COLOUR_SCOUT, COLOUR_WORKER
import heapq
import time

# creating the general sprite ant class with all its self states and variable declaration
class Ant(pygame.sprite.Sprite):
    def __init__(self, x, y, ant_type, environment, sprite_sheet_path, frame_width, frame_height):
        super().__init__()

        self.x = x
        self.y = y
        self.ant_type = ant_type
        self.environment = environment
        self.carrying_food = False
        self.path_to_nest = []

        # loading the sprite sheet and set up the animation frames -  didn't really work so i didnt use walking animations
        self.sprite_sheet = pygame.image.load(sprite_sheet_path).convert_alpha()

        # resize the sprite sheet to match the grid size
        self.sprite_sheet = pygame.transform.scale(self.sprite_sheet, (frame_width, frame_height))

        # adjustting the frame width and height to fit the grid
        self.frame_width = GRID_SIZE
        self.frame_height = GRID_SIZE
        self.frames = self.load_frames()

        self.current_frame = 0  # make sure it starts with the first frame for animation
        self.image = self.frames[self.current_frame]  # setting the initial image
        self.rect = self.image.get_rect(topleft=(self.x * GRID_SIZE, self.y * GRID_SIZE))

    # loading the frames of the animation
    def load_frames(self):
        frames = []
        # if the sprite sheet is horizontal the frames are arranged in a row
        for i in range(self.sprite_sheet.get_width() // self.frame_width):
            frame = self.sprite_sheet.subsurface((i * self.frame_width, 0, self.frame_width, self.frame_height))
            frame = pygame.transform.scale(frame, (GRID_SIZE, GRID_SIZE))  # resizeing each frame to match the GRID_SIZE
            frames.append(frame)
        return frames


    def draw(self, screen):
        screen.blit(self.image, self.rect.topleft)


# code for the scout ants
class ScoutAnt(Ant):
    def __init__(self, x, y, ant_type, environment):
        #sprite_sheet_path = "assets/IMG_4627.jpeg" - joke photo of my gf
        sprite_sheet_path = "assets/scout.png" # setting the img for the scout ant
        # declaring some variables and states
        frame_width, frame_height = 32, 32
        super().__init__(x, y, ant_type, environment, sprite_sheet_path, frame_width, frame_height)
        self.carrying_food = False
        self.path = []
        self.visited_food = set()  # Track food sources the scout ant has visited
        self.current_target = None

    # scout ants logic to find a food source
    def find_new_food_target(self):
        # find food that has not been found or claimed
        available_food = [
            food for food in self.environment.food_positions
            if food not in self.environment.found_food and food not in self.environment.claimed_food
        ]

        if available_food:
            # find the closest available food source
            self.current_target = min(
                available_food,
                key=lambda food: self.heuristic((self.x, self.y), food)
            )
            # mark the food as found and claimed
            self.environment.found_food.add(self.current_target)
            self.environment.claimed_food.add(self.current_target)
            self.path = self.find_fastest_path(self.x, self.y, self.current_target)
            print(f"ScoutAnt: Targeting new food source at {self.current_target}.") # debug print
        else:
            # if no new unvisited food sources it fallbacks to revisitable food
            revisitable_food = [
                food for food in self.environment.food_positions
                if food not in self.environment.claimed_food  # skip currently claimed food
            ]
            if revisitable_food:
                # Find the closest revisitable food source
                self.current_target = min(
                    revisitable_food,
                    key=lambda food: self.heuristic((self.x, self.y), food)
                )
                # marking the revisited food as claimed
                self.environment.claimed_food.add(self.current_target)
                self.path = self.find_fastest_path(self.x, self.y, self.current_target)
                print(f"ScoutAnt: Revisiting food source at {self.current_target}.")
            else:
                # if no food sources are available, move randomly
                print("ScoutAnt: No food sources available, moving randomly.")
                self.current_target = None
                self.move_randomly()

    # the main processing code for the scout ant
    def act(self):
        if self.carrying_food:
            # returning to the nest with food
            target_nest = self.environment.red_nest_position if "red" in self.ant_type else self.environment.blue_nest_position
            if (self.x, self.y) == target_nest:
                self.carrying_food = False
                self.path = []
                if self.current_target is not None:
                    self.environment.claimed_food.remove(self.current_target)
                    print(f"ScoutAnt: Delivered food from {self.current_target}.") # debugging prints
                self.current_target = None
                self.stop_leaving_pheromones()
            else:
                # leaves a pheromone trail if the food sources is not depleted
                if self.current_target not in self.environment.depleted_food:
                    self.leave_pheromone_trail()
                self.move_along_path()
        else:
            if self.current_target is None or self.current_target not in self.environment.food_positions:
                self.find_new_food_target()
            elif (self.x, self.y) == self.current_target:
                # pick up one piece of food and leave
                food_status = self.environment.food_positions[self.current_target]
                self.environment.food_positions[self.current_target] -= 1
                # Testing - print(f"ScoutAnt: Food status before update: {food_status}") -  debugging prints
                # Testing - print(f"ScoutAnt: Food status after update: {self.environment.food_positions[self.current_target]}") -  debugging prints
                if self.environment.food_positions[self.current_target] <= 0:
                    del self.environment.food_positions[self.current_target]
                    self.environment.depleted_food.add(self.current_target) # deletes the food from once its fully depleted
                    print(f"ScoutAnt: Resource at {self.current_target} depleted.") # debugging print
                self.carrying_food = True
                self.start_leaving_pheromones()
                # setting the appropriate nest for the type of ant
                target_nest = self.environment.red_nest_position if "red" in self.ant_type else self.environment.blue_nest_position
                self.path = self.find_fastest_path(self.x, self.y, target_nest)
            else:
                self.move_along_path()

    # follows the path
    def move_along_path(self):
        if self.path:
            next_position = self.path.pop(0)
            self.x, self.y = next_position
            self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)

    # code to leave a trail from the food source to the nest
    def leave_pheromone_trail(self):
        # define maximum pheromone intensity, so that it doesn't stack up too much and cause confusion
        max_pheromone_intensity = 0.2

        # leave a pheromone trail from the current tile
        if "red" in self.ant_type:
            if self.environment.pheromones_red[self.y][self.x] < max_pheromone_intensity:
                self.environment.pheromones_red[self.y][self.x] += 0.5
        elif "blue" in self.ant_type:
            if self.environment.pheromones_blue[self.y][self.x] < max_pheromone_intensity:
                self.environment.pheromones_blue[self.y][self.x] += 0.5

    #RESET trail to start it
    def start_leaving_pheromones(self):
        # Reset state for leaving pheromones
        pass

    # stopping the pheromones
    def stop_leaving_pheromones(self):
        # stop leaving pheromones
        pass

    # A* algorithim to find the fasest path to the food source
    def find_fastest_path(self, start_x, start_y, end_pos):
        open_list = []
        heapq.heappush(open_list, (0, (start_x, start_y)))
        came_from = {}
        g_costs = {(start_x, start_y): 0}
        f_costs = {(start_x, start_y): self.heuristic((start_x, start_y), end_pos)}

        while open_list:
            # pop the node with the lowest f cost
            current_cost, current_pos = heapq.heappop(open_list)

            # check if the current position is the destination
            if current_pos == end_pos:
                path = []
                while current_pos in came_from: # reconstruct the path by tracing back from the destination
                    path.append(current_pos)
                    current_pos = came_from[current_pos]
                path.reverse() # reverse the path to get it in the correct order (start to end)
                return path # return the constructed path

            for neighbor in self.get_neighbors(current_pos):
                # Calculate the tentative g-cost
                tentative_g_cost = g_costs[current_pos] + 1
                # if the neighbor hasnt been analysed
                if neighbor not in g_costs or tentative_g_cost < g_costs[neighbor]:
                    came_from[neighbor] = current_pos
                    g_costs[neighbor] = tentative_g_cost
                    f_costs[neighbor] = tentative_g_cost + self.heuristic(neighbor, end_pos)
                    # Add the neighbor to the open list with its f-cost
                    heapq.heappush(open_list, (f_costs[neighbor], neighbor))

        return []

    # function to calculate the Manhattan distance between two positions (pos1 and pos2)
    def heuristic(self, pos1, pos2):
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])

    # finds and returns a list of valid neighboring positions for a given position on the grid. to ensure the grid square is passable
    def get_neighbors(self, position):
        x, y = position
        neighbors = []
        if x > 0 and self.environment.grid[y][x - 1] != 3:  # Check left
            neighbors.append((x - 1, y))
        if x < self.environment.width - 1 and self.environment.grid[y][x + 1] != 3:  # Check right
            neighbors.append((x + 1, y))
        if y > 0 and self.environment.grid[y - 1][x] != 3:  # Check up
            neighbors.append((x, y - 1))
        if y < self.environment.height - 1 and self.environment.grid[y + 1][x] != 3:  # Check down
            neighbors.append((x, y + 1))
        return neighbors

    # function to make the ant move randomly once all the food is collected
    def move_randomly(self):
        # getting valid neighboring positions using the get_neighbors method
        valid_neighbors = self.get_neighbors((self.x, self.y))

        if valid_neighbors:
            # Choose a random valid neighboring position
            new_x, new_y = random.choice(valid_neighbors)
            self.x, self.y = new_x, new_y
            self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)
        else:
            #If no valid neighbor the ant stays in place
            print(f"{self.ant_type}: No valid moves from ({self.x}, {self.y}).") # DEBUG print

# function to define the working ants
class WorkerAnt(Ant):
    def __init__(self, x, y, ant_type, environment, index):
        sprite_sheet_path = "assets/worker.png"  # Path to the worker ant sprite sheet
        #sprite_sheet_path = "assets/IMG_4629.jpeg"  # joke pic of my gf
        frame_width, frame_height = 32, 32  # Each ant is 32x32 pixels
        super().__init__(x, y, ant_type, environment, sprite_sheet_path, frame_width, frame_height)
        self.carrying_food = False
        self.state = "waiting_to_leave"  # initial state for delay, makes sure the ants dont stack on top of eachother
        self.path = []  # declaring an empy list that is filled with the path to follow
        self.current_target = None
        self.last_position = []  # Track the last position to avoid backtracking
        self.leave_time = time.time() + index * 0.25  # Delay based on ant's index (1-second increments), to ensure the ant's don't stack up on the same block

    # main function that sets the status and updates self to run the according functions
    def act(self):

        if self.state == "waiting_to_leave":
            if time.time() >= self.leave_time:
                self.state = "searching_for_food"
        elif self.state == "searching_for_food":
            self.search_for_food()
        elif self.state == "carrying_food":
            self.return_to_nest()

    # searching for food functions connected to a pheromone path
    def search_for_food(self):
        max_pheromone = 0.3
        next_move = None
        found_food = False

        # select the correct pheromone trail based on the ant's colony
        if self.ant_type == "red":
            pheromone_map = self.environment.pheromones_red
        elif self.ant_type == "blue":
            pheromone_map = self.environment.pheromones_blue

        # searching nearby cells for food or pheromones
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = self.x + dx, self.y + dy
            if (
                0 <= nx < self.environment.width
                and 0 <= ny < self.environment.height
                and (nx, ny) != self.last_position  # helps the ants avoid immediately backtracking
                and (nx, ny) not in self.environment.depleted_food  # avoiding depleted food sources
            ):
                # Check for food at this position
                if (nx, ny) in self.environment.food_positions and self.environment.food_positions[(nx, ny)] > 0:
                    self.x, self.y = nx, ny
                    self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)
                    self.collect_food()
                    found_food = True
                    break

                # otherwise, follow the strongest pheromone trail
                pheromone_map = self.environment.pheromones_red if "red" in self.ant_type else self.environment.pheromones_blue
                if pheromone_map[ny][nx] > max_pheromone:
                    max_pheromone = pheromone_map[ny][nx]
                    next_move = (nx, ny)

        # no food found
        if not found_food:
            if next_move:
                # Move to the next strongest pheromone
                self.last_position = (self.x, self.y)  # updating last position before moving
                self.x, self.y = next_move
                self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)
            else:
                # No pheromone trails or foods detected in the area
                target_nest = self.environment.red_nest_position if "red" in self.ant_type else self.environment.blue_nest_position
                if (self.x, self.y) == target_nest:
                    print("WorkerAnt: At the nest, starting a new search for food or pheromones.") # debug print
                    self.random_walk() # ensures the ants dont get stuck at the nest
                else:
                    print(f"WorkerAnt: No trail at ({self.x}, {self.y}). Returning to nest.") # debug print
                    self.state = "carrying_food"
                    self.path = self.find_fastest_path(self.x, self.y, target_nest)

    # function for collecting food
    def collect_food(self):
        food_status = self.environment.food_positions[(self.x, self.y)]
        self.carrying_food = True
        self.state = "carrying_food"
        self.environment.food_positions[(self.x, self.y)] -= 1
        print(
            f"{self.ant_type.capitalize()} Ant: Collected food from ({self.x}, {self.y}). Remaining: {food_status - 1}")
        if self.environment.food_positions[(self.x, self.y)] <= 0:
            del self.environment.food_positions[(self.x, self.y)]
            print(f"{self.ant_type.capitalize()} Ant: Food at ({self.x}, {self.y}) depleted.")
        # track food collection for the right colour colony
        if self.ant_type == "red":
            self.environment.red_food_collected += 1
        elif self.ant_type == "blue":
            self.environment.blue_food_collected += 1
        # Setting path to nest
        target_nest = self.environment.red_nest_position if "red" in self.ant_type else self.environment.blue_nest_position
        self.path = self.find_fastest_path(self.x, self.y, target_nest)

    # return to the nest if food is picked up or the pheromone trail ends
    def return_to_nest(self):
        if self.path:
            next_position = self.path.pop(0)
            self.last_position = (self.x, self.y)
            self.x, self.y = next_position
            self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)
            #  leave pheromone trail
            self.leave_pheromone_trail()

        # Check if reached the nest
        target_nest = self.environment.red_nest_position if "red" in self.ant_type else self.environment.blue_nest_position
        if (self.x, self.y) == target_nest:
            if self.carrying_food:  # increase only if the ant is carrying food
                print(f"{self.ant_type.capitalize()} Ant: Delivered food to nest.") # debug print
                if "red" in self.ant_type:
                    self.environment.red_colony_food += 1
                elif "blue" in self.ant_type:
                    self.environment.blue_colony_food += 1
            # Reset ant state regardless of carrying food
            self.carrying_food = False
            self.state = "searching_for_food"
            self.path = []  # Reset path

    # leaving the trail
    def leave_pheromone_trail(self):
        # select the correct pheromone trail based on the ant's colony
        if self.ant_type == "red":
            self.environment.pheromones_red[self.y][self.x] += 1
        elif self.ant_type == "blue":
            self.environment.pheromones_blue[self.y][self.x] += 1
        print(f"{self.ant_type.capitalize()} Ant: Left pheromone at ({self.x}, {self.y}).")

    # A* pathfinding to find the fastest route to the target
    def find_fastest_path(self, start_x, start_y, end_pos):
        open_list = []
        heapq.heappush(open_list, (0, (start_x, start_y)))
        came_from = {}
        g_costs = {(start_x, start_y): 0}
        f_costs = {(start_x, start_y): self.heuristic((start_x, start_y), end_pos)}

        while open_list:
            _, current_pos = heapq.heappop(open_list)
            if current_pos == end_pos:
                # Reconstruct path
                path = []
                while current_pos in came_from:
                    path.append(current_pos)
                    current_pos = came_from[current_pos]
                path.reverse()
                return path

            for neighbor in self.get_neighbors(current_pos):
                tentative_g_cost = g_costs[current_pos] + 1
                if neighbor not in g_costs or tentative_g_cost < g_costs[neighbor]:
                    came_from[neighbor] = current_pos
                    g_costs[neighbor] = tentative_g_cost
                    f_costs[neighbor] = tentative_g_cost + self.heuristic(neighbor, end_pos)
                    heapq.heappush(open_list, (f_costs[neighbor], neighbor))

        return []  # Return empty path if no path is found

    def heuristic(self, pos1, pos2):
        # Heuristic function for A* Manhattan distance
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])

    # checking surrounding grid squares
    def get_neighbors(self, position):
        x, y = position
        neighbors = []
        if x > 0 and self.environment.grid[y][x - 1] != 3:  # Check left
            neighbors.append((x - 1, y))
        if x < self.environment.width - 1 and self.environment.grid[y][x + 1] != 3:  # Check right
            neighbors.append((x + 1, y))
        if y > 0 and self.environment.grid[y - 1][x] != 3:  # Check up
            neighbors.append((x, y - 1))
        if y < self.environment.height - 1 and self.environment.grid[y + 1][x] != 3:  # Check down
            neighbors.append((x, y + 1))
        return neighbors

    # randomly walk around if there is no pheromone trails detected
    def random_walk(self):
        # a random walk to explore new areas
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        random.shuffle(directions)
        for dx, dy in directions:
            nx, ny = self.x + dx, self.y + dy
            if (
                    0 <= nx < self.environment.width
                    and 0 <= ny < self.environment.height
                    and self.environment.grid[ny][nx] != 3  # avoid obstacles
            ):
                self.last_position = (self.x, self.y)  # update last position before moving
                self.x, self.y = nx, ny
                self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)
                break


# fighter ant class
class WarriorAnt(Ant):
    def __init__(self, x, y, ant_type, environment, scout_ant):
        sprite_sheet_path = "assets/ant.png" # img for the ant
        frame_width, frame_height = 32, 32
        super().__init__(x, y, ant_type, environment, sprite_sheet_path, frame_width, frame_height)
        self.scout_ant = scout_ant
        self.path = []

    # main acting function
    def act(self):
        scout_position = (self.scout_ant.x, self.scout_ant.y)

        if self.path and (self.x, self.y) != scout_position:
            next_position = self.path.pop(0)
            self.x, self.y = next_position
            self.rect.topleft = (self.x * GRID_SIZE, self.y * GRID_SIZE)
        else:
            self.path = self.find_fastest_path(self.x, self.y, scout_position)

        neighbors = self.get_neighbors((self.x, self.y))
        for nx, ny in neighbors:
            if self.is_enemy_ant(nx, ny):
                self.attack(nx, ny)

    # attack other ants, doesn't really work
    def attack(self, target_x, target_y):
        for ant in self.environment.ants:
            if ant.x == target_x and ant.y == target_y and ant.ant_type != self.ant_type:
                self.environment.ants.remove(ant)
                print(f"{self.ant_type} killed {ant.ant_type} at ({target_x}, {target_y}).")  # Test print
                break
    # checks if the nearby ant is an enemy
    def is_enemy_ant(self, x, y):
        for ant in self.environment.ants:
            if ant.x == x and ant.y == y and ant.ant_type != self.ant_type:
                return True
        return False

    # look at surrounding blocks to make sure they are traversable
    def get_neighbors(self, position):
        x, y = position
        neighbors = []
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.environment.width and 0 <= ny < self.environment.height and self.environment.grid[ny][nx] != 3:
                neighbors.append((nx, ny))
        return neighbors

    # A* algorithim to find the fastest path
    def find_fastest_path(self, start_x, start_y, end_pos):
        open_list = []
        heapq.heappush(open_list, (0, (start_x, start_y)))
        came_from = {}
        g_costs = {(start_x, start_y): 0}
        f_costs = {(start_x, start_y): self.heuristic((start_x, start_y), end_pos)}

        while open_list:
            _, current_pos = heapq.heappop(open_list)
            if current_pos == end_pos:
                path = []
                while current_pos in came_from:
                    path.append(current_pos)
                    current_pos = came_from[current_pos]
                path.reverse()
                return path

            for neighbor in self.get_neighbors(current_pos):
                tentative_g_cost = g_costs[current_pos] + 1
                if neighbor not in g_costs or tentative_g_cost < g_costs[neighbor]:
                    came_from[neighbor] = current_pos
                    g_costs[neighbor] = tentative_g_cost
                    f_costs[neighbor] = tentative_g_cost + self.heuristic(neighbor, end_pos)
                    heapq.heappush(open_list, (f_costs[neighbor], neighbor))

        return []

    # Heuristic function for A* Manhattan distance
    def heuristic(self, pos1, pos2):
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])


