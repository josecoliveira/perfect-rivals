from itertools import combinations
import json


def find_valid_teams(heroes, required_heroes=None):

    # Group heroes by their roles (each hero can have multiple roles)
    vanguards = [h for h in heroes if "Vanguard" in h["roles"]]
    duelists = [h for h in heroes if "Duelist" in h["roles"]]
    strategists = [h for h in heroes if "Strategist" in h["roles"]]

    # Map each hero name to the set of heroes they have a team-up relationship with (directed)
    # To handle "either direction" validation, we store both targets and sources
    relationships = {h["name"]: set(h["team_ups"]) for h in heroes}

    valid_teams = []

    # Generate all valid 2-2-2 combinations
    vanguard_combos = list(combinations(vanguards, 2))
    duelist_combos = list(combinations(duelists, 2))
    strategist_combos = list(combinations(strategists, 2))

    for t_pair in vanguard_combos:
        for d_pair in duelist_combos:
            for s_pair in strategist_combos:
                # Form the candidate team of 6 heroes
                candidate_team = list(t_pair + d_pair + s_pair)
                candidate_names = set(h["name"] for h in candidate_team)

                # A hero with multiple roles (e.g., Deadpool) can only appear once in a team
                if len(candidate_names) != 6:
                    continue

                # Track which heroes have an activated team-up within this group
                activated_heroes = set()

                # Check every pair in the candidate team to see if a relationship exists
                for h1 in candidate_team:
                    for h2 in candidate_team:
                        if h1["name"] != h2["name"]:
                            # If h1 targets h2, or h2 targets h1, the bond is active for both in the subgraph
                            if (
                                h2["name"] in relationships[h1["name"]]
                                or h1["name"] in relationships[h2["name"]]
                            ):
                                activated_heroes.add(h1["name"])
                                activated_heroes.add(h2["name"])

                # Condition: Every node in the induced subgraph must have at least one incident edge
                if len(activated_heroes) == 6:
                    team_names = [h["name"] for h in candidate_team]

                    # If required heroes are specified, skip teams that don't include all of them
                    if required_heroes:
                        if not all(h in team_names for h in required_heroes):
                            continue

                    valid_teams.append(team_names)

    return valid_teams


def get_active_team_ups(team, heroes):
    """Return each hero's active team-up partners, in team order."""
    relationships = {h["name"]: set(h["team_ups"]) for h in heroes}
    return [
        [
            partner
            for partner in team
            if partner != hero
            and (
                partner in relationships[hero]
                or hero in relationships[partner]
            )
        ]
        for hero in team
    ]


if __name__ == "__main__":
    # Load heroes data from external JSON file
    with open("heroes.json", "r") as f:
        heroes_data = json.load(f)

    # Run the function and print results
    teams = find_valid_teams(heroes_data, ["Gambit", "Cyclops", "Angela", "Rogue"])

    print(f"Found {len(teams)} valid team compositions:\n")
    for idx, team in enumerate(teams, 1):
        print(f"Team {idx}:")
        print(f"  Vanguards:   {team[0]}, {team[1]}")
        print(f"  Duelists:    {team[2]}, {team[3]}")
        print(f"  Strategists: {team[4]}, {team[5]}")
        print("-" * 40)
