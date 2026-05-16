import json
from decimal import Decimal, ROUND_HALF_UP
import sys

ENERGY_STEP = Decimal("0.01")

def to_units(value):
    return int(
        (Decimal(str(value)) / ENERGY_STEP).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def cheapest_generators(generators, demand, hour):
    demand_units = to_units(demand)

    options = []

    for g in generators:
        energy = g["generation"][hour]
        energy_units = to_units(energy)

        if energy_units > 0:
            cost = Decimal(str(g["cost_per_unit"])) * Decimal(str(energy))

            options.append({
                "name": g["name"],
                "energy_units": energy_units,
                "energy": energy,
                "cost": cost
            })

    max_energy_units = sum(g["energy_units"] for g in options)

    if max_energy_units < demand_units:
        return None

    INF = Decimal("Infinity")

    dp = [INF] * (demand_units + 1)
    selected = [[] for _ in range(demand_units + 1)]

    dp[0] = Decimal("0")

    for gen in options:
        new_dp = dp[:]
        new_selected = [lst[:] for lst in selected]

        for current_energy in range(demand_units + 1):
            if dp[current_energy] != INF:
                next_energy = current_energy + gen["energy_units"]

                if next_energy > demand_units:
                    next_energy = demand_units

                next_cost = dp[current_energy] + gen["cost"]

                if next_cost < new_dp[next_energy]:
                    new_dp[next_energy] = next_cost
                    new_selected[next_energy] = selected[current_energy] + [gen["name"]]

        dp = new_dp
        selected = new_selected

    chosen_generators = selected[demand_units]

    return {
        "generators": chosen_generators,
        "cost": float(dp[demand_units]),
    }
        
def greedy_consumer_selection(consumers, gen, hour):
    used_energy = Decimal("0")
    available_energy = Decimal(str(gen))

    dissatisfied_consumers = []

    sorted_consumers = sorted(
        consumers,
        key=lambda consumer: Decimal(str(consumer["demand"][hour]))
    )

    for consumer in sorted_consumers:
        consumer_demand = Decimal(str(consumer["demand"][hour]))

        if used_energy + consumer_demand <= available_energy:
            used_energy += consumer_demand
        else:
            dissatisfied_consumers.append(consumer["name"])

    return {
        "dissatisfied_consumers": dissatisfied_consumers,
        "used_energy": float(used_energy)
    }

     
def get_hour_info(consumers, generators, i):
    cons = sum([s['demand'][i] for s in consumers])
    gen = sum([s['generation'][i] for s in generators])
    return cons, gen
     
def read_data(path):
    with open(path, 'r', encoding="utf-8") as file:
        data = json.load(file)
        return data

def programma(path):
    data = read_data(path)
    consumers = data["consumers"]
    generators = data["generators"]

    table = {}

    for i in range(24):
        cons, gen = get_hour_info(consumers, generators, i)

        if cons <= gen:
            res_hour = cheapest_generators(generators, cons, i)

            if res_hour is None:
                res_hour = {
                    "generators": [],
                    "cost": 0
                }

            table[f"Hour {i}"] = res_hour

        else:
            res_cons = greedy_consumer_selection(consumers, gen, i)
            new_cons = res_cons["used_energy"]

            res_hour = cheapest_generators(generators, new_cons, i)

            if res_hour is None:
                res_hour = {
                    "generators": [],
                    "cost": 0,
                }

            res_hour["dissatisfied_consumers"] = res_cons["dissatisfied_consumers"]
            table[f"Hour {i}"] = res_hour

    print(json.dumps(table, indent=4, ensure_ascii=False))


if len(sys.argv) < 2:
    print("Usage: python3 main.py <path_to_json>")
    sys.exit(1)

path = sys.argv[1]
programma(path)

