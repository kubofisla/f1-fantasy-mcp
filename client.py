import time
import httpx
from typing import Dict, Any, List, Optional

BASE_URL = "https://fantasy.formula1.com/feeds/drivers"

class F1FantasyClient:
    def __init__(self):
        self.client = httpx.AsyncClient(headers={'User-Agent': 'Mozilla/5.0'})
        self._latest_gw: Optional[int] = None
        self._gw_cache: Dict[int, Any] = {}
        self._cache_timestamp: Dict[int, float] = {}
        self._CACHE_TTL = 3600  # 1 hour cache TTL for regular fetching

    async def get_latest_gameweek(self) -> int:
        """Find the latest available gameweek feed by probing upward."""
        # A simple linear probe. If we already know a valid gameweek, start from there.
        start_gw = self._latest_gw if self._latest_gw else 1
        
        last_ok = None
        for n in range(start_gw, 40):
            url = f"{BASE_URL}/{n}_en.json"
            try:
                response = await self.client.get(url, params={"buster": str(int(time.time()))})
                if response.status_code == 200:
                    data = response.json()
                    if "Data" in data and "Value" in data["Data"]:
                        last_ok = n
                        self._latest_gw = n
                    else:
                        break
                else:
                    break
            except Exception:
                break
        
        if last_ok is None:
            # Maybe it failed to fetch, return last known or raise
            if self._latest_gw:
                return self._latest_gw
            raise RuntimeError("Could not determine latest gameweek.")
            
        return last_ok

    async def get_gameweek_data(self, gameweek: int, bypass_cache: bool = False) -> List[Dict[str, Any]]:
        """Fetch the JSON payload for a specific gameweek."""
        current_time = time.time()
        
        # Check cache
        if not bypass_cache and gameweek in self._gw_cache:
            if current_time - self._cache_timestamp.get(gameweek, 0) < self._CACHE_TTL:
                return self._gw_cache[gameweek]
                
        url = f"{BASE_URL}/{gameweek}_en.json"
        response = await self.client.get(url, params={"buster": str(int(time.time()))})
        response.raise_for_status()
        data = response.json()
        
        players = data.get("Data", {}).get("Value", [])
        
        # Update cache
        self._gw_cache[gameweek] = players
        self._cache_timestamp[gameweek] = current_time
        
        return players

    async def get_market_sentiment(self) -> List[Dict[str, Any]]:
        """Fetch live market sentiment including AvgPPM."""
        latest_gw = await self.get_latest_gameweek()
        # Always bypass cache for market sentiment to get live data
        players = await self.get_gameweek_data(latest_gw, bypass_cache=True)
        
        market = []
        for p in players:
            name = p.get("FUllName") or p.get("FullName")
            price = float(p.get("Value", 0))
            old_price = float(p.get("OldPlayerValue", price))
            price_delta = round(price - old_price, 2)
            ownership = float(p.get("SelectedPercentage", 0))
            points = float(p.get("OverallPpints", 0))
            
            # AvgPPM: Average Points Per Million
            # If price is 0 (shouldn't happen), avg_ppm is 0
            avg_ppm = round(points / price, 2) if price > 0 else 0.0
            
            market.append({
                "id": p.get("PlayerId"),
                "name": name,
                "team": p.get("TeamName"),
                "position": p.get("PositionName"),
                "price": price,
                "price_delta": price_delta,
                "ownership_percent": ownership,
                "total_points": points,
                "avg_ppm": avg_ppm,
                "is_active": p.get("IsActive") == "1"
            })
            
        # Sort by avg_ppm descending
        market.sort(key=lambda x: x["avg_ppm"], reverse=True)
        return market

    async def get_player_point_breakdown(self, player_name_or_id: str, gameweek: Optional[int] = None) -> Dict[str, Any]:
        """Fetch point breakdown for a specific gameweek. If no gameweek is provided, use the latest."""
        if gameweek is None:
            gameweek = await self.get_latest_gameweek()
            
        players = await self.get_gameweek_data(gameweek)
        
        target_player = None
        for p in players:
            name = p.get("FUllName") or p.get("FullName")
            if str(p.get("PlayerId")) == str(player_name_or_id) or (name and name.lower() == str(player_name_or_id).lower()):
                target_player = p
                break
                
        if not target_player:
            raise ValueError(f"Player '{player_name_or_id}' not found in gameweek {gameweek}.")
            
        stats = target_player.get("AdditionalStats", {})
        
        # If gameweek > 1, we should calculate the difference from the previous gameweek to get the isolated breakdown
        isolated_stats = stats
        if gameweek > 1:
            try:
                prev_players = await self.get_gameweek_data(gameweek - 1)
                for pp in prev_players:
                    p_name = pp.get("FUllName") or pp.get("FullName")
                    if str(pp.get("PlayerId")) == str(target_player.get("PlayerId")):
                        prev_stats = pp.get("AdditionalStats", {})
                        isolated_stats = {}
                        for k, v in stats.items():
                            isolated_stats[k] = v - prev_stats.get(k, 0)
                        break
            except Exception as e:
                # If we fail to fetch previous gameweek, we'll return the cumulative stats
                pass
        
        return {
            "gameweek": gameweek,
            "player_id": target_player.get("PlayerId"),
            "name": target_player.get("FUllName") or target_player.get("FullName"),
            "team": target_player.get("TeamName"),
            "position": target_player.get("PositionName"),
            "overall_points_cumulative": target_player.get("OverallPpints"),
            "gameday_points": target_player.get("GamedayPoints"),
            "breakdown": isolated_stats
        }
