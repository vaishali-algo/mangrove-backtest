# 1  - initial population would be various strategies
# 2  - calculate fitness would run the backtest (randomly select assets and time frames) each generation and evaluate  sharpe, sortino, irr, max drawdown, max drawdown duration
# 2a - need to come up with a normalized, weighted function for this and have different strategies based on different risk profiles (i.e. low risk would want a high sharpe/sortino, minimal drawdown and drawdown duration, high risk would only care about irr, etc)
# 2b - keep track of a fitness cache, where the key is a tuple of strategy params and the value is the fitness
# 2c - determine best strategy
# 2d - determine if it's time to exit
# 3  - (optional) calculate dynamic elite, mutate, and crossover rates
# 4  - elites is elites the normal way
# 5  - offspring = crossover by strategy params (i.e. fast, slow, stop loss, rsi, ...)
# 6  - offspring = mutate alters a strategy param by a small amount (define that amount?)
# 6a - for genes that are deleted, we would need to keep track of them so that they can be added back
# 7  - new population = elites + offspring
# 7a - go to step 2


import numpy as np

import random

import heapq

import matplotlib.pyplot as plt


# def calc_target_fitness(W, D, R):


#     # Calculate the total reward available

#     total_reward = sum(R)


#     # Calculate the total distance for a round trip to each waypoint from the start

#     total_distance = sum([2 * D[w_s, w] for w in W])


#     # If we can visit all waypoints within d_max, set target_fitness to total_reward

#     if total_distance <= d_max:

#         target_fitness = total_reward

#     else:

#         # Otherwise, we estimate the maximum possible reward we can collect based on the ratio of d_max to total_distance

#         target_fitness = total_reward / len(W) / d_max * total_distance

#     return target_fitness


target_fitness = 1.0  # this would be the the most desirable weighted score


def generate_initial_individual():

    # this needs to have a list of custom, their parameters, and the range of parameters

    # i.e. think of keras hparams!

    # it should return a json in the proper format defined by a yaml file

    return individual


def calculate_fitness(individual, weights=[]):

    total_reward = 0.0

    # this should call the backtest function, and that function should be specific to the asset being traded

    # sharpe, sortino, irr, max_drawdown, max_drawdown_duration

    # return_vals = backtest(individual) # this returns a dictionary with the above keys

    scaling_factors = {
        "sharpe": None,
        "sortino": None,
        "irr": -1,  # how to scale this?
        "max_drawdown": -1,  # how to scale this?
        "max_drawdown_duration": -1,  # how to scale this?
    }

    # easy button is to start just with sharpe

    _reward = weigths * return_vals

    # this is pseudocode

    # _reward = scaling_factors * reward

    # total_reward = sum(_reward)/len(_reward)

    return total_reward


def calculate_shared_fitness(individual, population, sigma_share):

    raw_fitness = get_fitness(individual)

    denominator = sum(
        sharing_function(individual, other, sigma_share) for other in population
    )

    return raw_fitness / denominator


def crossover(parent1, parent2):

    child = parent1[: len(parent1) // 2] + parent2[len(parent1) // 2 :]

    child = list(dict.fromkeys(child))  # remove duplicates

    return child


def mutate(individual, mutation_rate):

    if random.random() < mutation_rate:

        if random.random() < 0.5 and len(individual) > 1:  # random deletion

            del individual[random.randint(0, len(individual) - 1)]

        elif len(individual) < len(W_excluding_goal):  # random addition

            new_waypoint = random.choice(list(set(W_excluding_goal) - set(individual)))

            individual.insert(random.randint(0, len(individual)), new_waypoint)

    return individual


# Calculate distance of the best individual


def calculate_distance(individual):

    total_distance = sum(
        D[individual[i - 1], individual[i]] for i in range(1, len(individual))
    )

    total_distance += D[w_s, individual[0]] + D[individual[-1], w_s]

    return total_distance


# Define calculate_time


def calculate_time(individual):

    total_time = sum(
        T[individual[i - 1], individual[i]] for i in range(1, len(individual))
    )

    total_time += T[w_s, individual[0]] + T[individual[-1], w_s]

    return total_time


def calc_diversity(population):

    total_distance = 0

    for i in range(len(population)):

        for j in range(i + 1, len(population)):

            total_distance += hamming_distance(population[i], population[j])

    # Average distance:

    average_distance = total_distance / (
        0.5 * len(population) * (len(population) - 1)
    )  # Combination of n choose 2

    return average_distance


def hamming_distance(individual1, individual2):

    return sum(el1 != el2 for el1, el2 in zip(individual1, individual2))


def sharing_function(individual1, individual2, sigma_share):

    similarity = len(set(individual1) & set(individual2)) / len(
        set(individual1) | set(individual2)
    )

    return 1 - similarity if similarity < sigma_share else 0


def cut_worst_gene_crossover(parent1, parent2):
    def find_worst_gene(individual):

        worst_gene_index = None

        worst_gene_cost = float("-inf")

        for i in range(1, len(individual)):

            previous = individual[i - 1]

            current = individual[i]

            if i < len(individual) - 1:

                next = individual[i + 1]

            else:

                next = individual[0]

            distance = D[previous, current] + D[current, next]

            time = T[previous, current] + T[current, next]

            reward = R[current]

            cost = (distance + time) / reward

            if cost > worst_gene_cost:

                worst_gene_cost = cost

                worst_gene_index = i

        return worst_gene_index

    # Find the worst gene in each parent

    worst_gene_parent1 = find_worst_gene(parent1)

    worst_gene_parent2 = find_worst_gene(parent2)

    # Cut each parent at the worst gene

    parent1_first_half = parent1[:worst_gene_parent1]

    parent1_second_half = parent1[worst_gene_parent1:]

    parent2_first_half = parent2[:worst_gene_parent2]

    parent2_second_half = parent2[worst_gene_parent2:]

    # Recombine the parents

    child1 = parent1_first_half + parent2_second_half

    child2 = parent2_first_half + parent1_second_half

    if np.random.random() > 0.5:

        return child1

    else:

        return child2


# Define a function to get fitness that uses the cache


def get_fitness(individual):

    global fitness_cache

    # Convert individual to a hashable type (e.g., a tuple) to use as dictionary key

    key = tuple(individual)

    if key not in fitness_cache:

        fitness_cache[key] = calculate_fitness(individual)

    return fitness_cache[key]


# Initialize

n_waypoints = 15

W = list(range(n_waypoints))  # List of waypoints

np.random.seed(42)  # For reproducibility

D = np.random.randint(5, 20, size=(n_waypoints, n_waypoints))  # Distance matrix

R = np.random.choice([1, 2, 3, 4, 5, 0], n_waypoints, replace=True)  # Reward vector

d_max = 50  # Maximum distance

w_s = w_g = 0  # Starting and goal waypoint

B = 5  # Beam width

W_excluding_goal = [w for w in W if w != w_s]  # non goal waypoints

remaining_waypoints = W_excluding_goal.copy()


# Constants

sigma_share = 100


t_max = d_max


T = D.copy()


num_generations = 200

population_size = 600


# Initialize the cache (should be done outside the main loop)

fitness_cache = {}


# Exclude the start/goal waypoint from the waypoint list

W_excluding_goal = [w for w in W if w != w_s]


# Calculate desirability of each waypoint (higher is better)

desirabilities = [R[w] / D[w_s, w] if D[w_s, w] != 0 else 0 for w in W_excluding_goal]


# Normalize desirabilities to sum to 1, so they can be used as probabilities

desirabilities = [des / sum(desirabilities) for des in desirabilities]


target_fitness = calc_target_fitness(W, D, R)


# Generate the initial population

population = [generate_initial_individual() for _ in range(population_size)]

len(population)

# Generate the initial population

# population = [random.sample(W_excluding_goal, random.randint(1, len(W_excluding_goal))) for _ in range(population_size)]


x = []

y = []


# Genetic algorithm

best_so_far = None

best_fitness_so_far = -1


improvement_iterations = int(num_generations * 0.1)

same_score = 0

restart = 0

best_found = 0

best_on_restart = None

scores = []

cxr = []

mtr = []

elt = []


crossover_rate = 0.7

mutation_rate = 0.7

elite_rate = 0.2

elite_size = 0.2


use_shared_fitness = False


for generation in range(num_generations):  # tqdm(range(num_generations)):

    cxr.append(crossover_rate)

    mtr.append(mutation_rate)

    elt.append(elite_rate)

    diversity = calc_diversity(population)

    x.append(generation)

    y.append(diversity)

    # Calculate fitness for each individual

    population = [individual for individual in population if individual]

    fitness_values = [float(get_fitness(individual)) for individual in population]

    if use_shared_fitness:

        shared_fitness_values = [
            calculate_shared_fitness(individual, population, sigma_share)
            for individual in population
        ]

    if max(fitness_values) == 0:

        print("No feasible solution found.")

        break

    # Calculate the average fitness of the population

    avg_fitness = sum(get_fitness(individual) for individual in population) / len(
        population
    )

    # print(f'avg_fitness: {avg_fitness}, diversity: {diversity}')

    # Set the crossover rate based on the average fitness

    if (
        (
            best_fitness_so_far < target_fitness
            and avg_fitness < target_fitness * 0.75
            and diversity < 2
        )
        or generation < int(num_generations / 5)
        or same_score >= improvement_iterations
    ):

        print("............................................")

        crossover_rate = 0.7

        mutation_rate = 0.7

        elite_rate = 0.2

        if same_score >= 2 * improvement_iterations:

            print(".  .  .  .  .  .  .  . .  .  .  .  .  .  .  . ")

            best_on_restart = best_so_far

            crossover_rate = 0.9

            mutation_rate = 0.9

            elite_rate = 0.1

            if restart == 3:

                break

            pop = [
                generate_initial_individual() for _ in range(int(population_size / 2))
            ]

            # Create a list of tuples (individual, fitness)

            if use_shared_fitness:

                population_with_fitness = list(zip(population, shared_fitness_values))

            else:

                population_with_fitness = list(zip(population, fitness_values))

            # Sort the list of tuples based on the fitness value, in descending order

            population_with_fitness.sort(key=lambda x: x[1], reverse=True)

            # Keep the first half of the population

            population_with_fitness = population_with_fitness[
                : int(population_size / 2)
            ]

            # Unzip the list of tuples to get back the sorted population

            population, _ = zip(*population_with_fitness)

            population = list(population) + pop

            restart = restart + 1

            same_score = 0

    else:

        print("____________________________________________")

        crossover_rate = 0.4

        mutation_rate = 0.4

        elite_rate = 0.25

        best_found = best_found + 1

    if best_fitness_so_far > target_fitness * 1.25:

        print("-------------------------------------------")

        crossover_rate = 0.25

        mutation_rate = 0.25

        elite_rate = 0.5

        best_found = best_found + 1

    if best_found >= int(num_generations / 6) or (
        best_so_far == best_on_restart
        and best_fitness_so_far > target_fitness
        and generation > int(num_generations * 0.75)
        and restart >= 3
    ):

        print("likely the best has been found!")

        break

    # Perform selection

    # parents = random.choices(population, weights=fitness_values, k=2)

    # Define the elite size (e.g. 10% of the population)

    elite_size = int(elite_rate * population_size)

    # Select the elites

    if use_shared_fitness:

        elites = sorted(
            population,
            key=lambda x: calculate_shared_fitness(x, population, sigma_share),
            reverse=True,
        )[:elite_size]

    else:

        elites = sorted(population, key=get_fitness, reverse=True)[:elite_size]

    # Perform crossover with the adjusted rate

    offspring = []

    for _ in range(population_size - elite_size):

        if random.random() < crossover_rate:

            if use_shared_fitness:

                parents = random.choices(population, weights=shared_fitness_values, k=2)

            else:

                parents = random.choices(population, weights=fitness_values, k=2)

            if same_score >= 1.5 * improvement_iterations:

                offspring.append(cut_worst_gene_crossover(parents[0], parents[1]))

            else:

                offspring.append(crossover(parents[0], parents[1]))

        else:

            offspring.append(random.choice(population))

    # Perform mutation on the offspring only

    offspring = [mutate(child, mutation_rate) for child in offspring]

    # Create new population with the elites and offspring

    population = elites + offspring

    best_individual_current_gen = max(population, key=get_fitness)

    best_fitness_current_gen = get_fitness(best_individual_current_gen)

    # If the best individual of the current generation is better than the best so far,

    # update the best so far

    if best_fitness_current_gen > best_fitness_so_far:

        best_so_far = [int(v) for v in best_individual_current_gen]

        best_fitness_so_far = best_fitness_current_gen

        same_score = 0

        best_found = 0

    else:

        same_score = same_score + 1

    print(best_fitness_so_far, calculate_distance(best_so_far), best_so_far)

    scores.append(best_fitness_so_far)


best_individual = best_so_far

best_fitness = best_fitness_so_far

best_distance = calculate_distance(best_individual)


# Add start/goal waypoint to the start and end of the best individual

best_individual = [w_s] + best_individual + [w_s]


best_time = calculate_time(best_individual)


print("Best individual: ", best_individual)

print("Best fitness: ", best_fitness)

print("Total distance: ", best_distance)

print("total time: ", best_time)


plt.plot(scores)

plt.show()

plt.plot(cxr)

plt.show()

plt.plot(mtr)

plt.show()

plt.plot(elt)

plt.show()
