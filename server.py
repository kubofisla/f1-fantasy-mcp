import asyncio
import json
from mcp.server.fastmcp import FastMCP
from typing import List, Optional, Dict, Any

from client import F1FantasyClient
from optimizer import optimize_team_budget

# Create the MCP server
mcp = FastMCP("F1 Fantasy Strategist")

f1_client = F1FantasyClient()

@mcp.tool()
async def get_market_sentiment() -> str:
    """
    Fetches live driver and constructor market prices, deltas, and average points per million (AvgPPM). 
    Use this to 'Catch the Trend' and see who is appreciating in value.
    """
    data = await f1_client.get_market_sentiment()
    return json.dumps(data, indent=2)

@mcp.tool()
async def get_player_point_breakdown(player_name: str, gameweek: Optional[int] = None) -> str:
    """
    Fetches the exact, official point ledger for a specific driver or constructor for a specific gameweek. 
    Use this to understand WHY a player scored points (e.g. overtakes vs dotd).
    
    Args:
        player_name: The exact name of the player or constructor (e.g., 'Max Verstappen', 'Ferrari').
        gameweek: Optional. The specific gameweek (round) to fetch. If omitted, uses the latest gameweek.
    """
    data = await f1_client.get_player_point_breakdown(player_name, gameweek)
    return json.dumps(data, indent=2)

@mcp.tool()
async def optimize_budget(budget: float, fixed_players: Optional[List[str]] = None, objective: str = "total_points") -> str:
    """
    Solves the Knapsack problem to find the mathematically optimal team composition within given budget constraints.
    
    Args:
        budget: Your available budget in millions (e.g. 100.5).
        fixed_players: Optional. List of exact player/constructor names you want to lock into the team.
        objective: The metric to maximize. Options: 'total_points', 'avg_ppm', 'price_delta'. Defaults to 'total_points'.
    """
    players = await f1_client.get_market_sentiment()
    data = optimize_team_budget(players, budget, fixed_players, objective)
    return json.dumps(data, indent=2)

if __name__ == "__main__":
    mcp.run(transport="stdio")
