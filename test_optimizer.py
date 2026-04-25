import asyncio
from client import F1FantasyClient
from optimizer import optimize_team_budget

async def main():
    client = F1FantasyClient()
    market = await client.get_market_sentiment()
    
    print("Testing basic optimization (No fixed players, objective: total_points)...")
    res1 = optimize_team_budget(market, 105.0, objective="total_points")
    print(res1)
    
    print("\nTesting fixed players optimization (Lando Norris + McLaren)...")
    res2 = optimize_team_budget(market, 105.0, fixed_players=["Lando Norris", "McLaren"], objective="total_points")
    print(res2)
    
if __name__ == "__main__":
    asyncio.run(main())