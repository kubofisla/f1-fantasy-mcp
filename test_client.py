import asyncio
from client import F1FantasyClient

async def main():
    client = F1FantasyClient()
    
    print("Fetching market sentiment...")
    market = await client.get_market_sentiment()
    for p in market[:5]:
        print(f"{p['name']} ({p['team']}) - Price: {p['price']}, Delta: {p['price_delta']}, AvgPPM: {p['avg_ppm']}")
        
    print("\nFetching breakdown for Max Verstappen (Round 2)...")
    breakdown = await client.get_player_point_breakdown("Max Verstappen", 2)
    print(breakdown)

if __name__ == "__main__":
    asyncio.run(main())
