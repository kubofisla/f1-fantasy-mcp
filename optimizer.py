import pulp
from typing import List, Dict, Any, Optional

def optimize_team_budget(players: List[Dict[str, Any]], budget: float, fixed_players: Optional[List[str]] = None, objective: str = "avg_ppm") -> Dict[str, Any]:
    """
    Optimizes a fantasy team given a list of players, a budget, and an optional list of fixed player names.
    The objective can be "avg_ppm" or "total_points".
    Rules: Exactly 5 drivers and 2 constructors.
    """
    prob = pulp.LpProblem("F1_Fantasy_Optimization", pulp.LpMaximize)

    # Variables for each player (1 if selected, 0 otherwise)
    player_vars = {}
    for p in players:
        if not p.get("is_active"): continue
        player_vars[p["id"]] = pulp.LpVariable(f"player_{p['id']}", cat="Binary")

    # Objective function
    obj_terms = []
    for p in players:
        if not p.get("is_active"): continue
        val = p.get(objective, 0.0)
        obj_terms.append(player_vars[p["id"]] * val)
    prob += pulp.lpSum(obj_terms)

    # Constraints
    # 1. Budget constraint
    budget_terms = []
    for p in players:
        if not p.get("is_active"): continue
        budget_terms.append(player_vars[p["id"]] * p["price"])
    prob += pulp.lpSum(budget_terms) <= budget

    # 2. Number of drivers constraint
    driver_terms = []
    for p in players:
        if not p.get("is_active"): continue
        if p["position"] == "DRIVER":
            driver_terms.append(player_vars[p["id"]])
    prob += pulp.lpSum(driver_terms) == 5

    # 3. Number of constructors constraint
    constructor_terms = []
    for p in players:
        if not p.get("is_active"): continue
        if p["position"] == "CONSTRUCTOR":
            constructor_terms.append(player_vars[p["id"]])
    prob += pulp.lpSum(constructor_terms) == 2

    # 4. Fixed players constraint
    if fixed_players:
        fixed_names = [f.lower() for f in fixed_players]
        for p in players:
            if not p.get("is_active"): continue
            if p["name"].lower() in fixed_names:
                prob += player_vars[p["id"]] == 1
                
    # Also restrict the problem size to active players
    
    # Solve the problem
    # Try to suppress output
    prob.solve(pulp.PULP_CBC_CMD(msg=0))

    if pulp.LpStatus[prob.status] != 'Optimal':
        return {"error": f"Optimization failed: {pulp.LpStatus[prob.status]}. Please check constraints (e.g., budget too low for fixed players)."}

    selected_players = []
    total_cost = 0.0
    total_obj = 0.0

    for p in players:
        if not p.get("is_active"): continue
        if pulp.value(player_vars[p["id"]]) == 1.0:
            selected_players.append({
                "name": p["name"],
                "position": p["position"],
                "price": p["price"],
                "total_points": p["total_points"],
                "avg_ppm": p["avg_ppm"]
            })
            total_cost += p["price"]
            total_obj += p.get(objective, 0.0)
            
    # Sort: Constructors first, then drivers by price
    selected_players.sort(key=lambda x: (x["position"] == "DRIVER", -x["price"]))

    return {
        "budget": budget,
        "total_cost": round(total_cost, 1),
        "remaining_budget": round(budget - total_cost, 1),
        "objective": objective,
        "objective_value": round(total_obj, 2),
        "team": selected_players
    }
