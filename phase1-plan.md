# F1 Fantasy MCP Server - Phase 1 Plan

## Goal
Build a Python-based Model Context Protocol (MCP) server that provides an LLM with real-time, mathematically accurate data from the official F1 Fantasy game. The LLM will use this data to execute the strategies defined in `basic-manual.md` (e.g., "Budget is King", prioritizing Constructors, identifying high AvgPPM).

## Core Philosophy
1.  **Data Source:** The server will strictly use the official F1 Fantasy CDN JSON feeds (`fantasy.formula1.com/feeds/drivers/{gameweek}_en.json?buster={timestamp}`). This feed is continuously updated throughout the week, providing live price deltas and ownership percentages.
2.  **No Scraping:** We will avoid fragile web scraping of third-party aggregators (like F1 Fantasy Tools) and will not use third-party pip packages that might break when F1 updates their backend. We will use direct `httpx` requests.
3.  **Server Does the Math:** LLMs are notoriously bad at deterministic arithmetic and solving the Knapsack problem (budget optimization). The MCP server will calculate Average Points Per Million (AvgPPM), price deltas, and validate budget constraints before handing the data to the LLM.
4.  **No Reverse-Engineering Points:** We will extract the *exact* official point breakdowns (e.g., `overtaking_pts`, `q3_finishes_pts`, `total_dnf_dq_pts`) directly from the F1 Fantasy API's `AdditionalStats` object. We will not attempt to calculate these from general racing APIs (like Ergast/Jolpi), which lack critical fantasy-specific data like Driver of the Day or Constructor Pitstops.

## Architecture & Tools (Phase 1 - Public Data)
Phase 1 focuses entirely on public market data and historical performance, requiring no user authentication.

### Tool 1: `get_market_sentiment()`
*   **Purpose:** Fetches the *live* driver and constructor market. Essential for the "Catch the Trend" strategy.
*   **Implementation:** 
    *   Hits the latest gameweek JSON feed with a cache-buster parameter to ensure live data.
    *   Calculates the `price_delta` (`Value - OldPlayerValue`).
    *   Calculates the `AvgPPM` (Average Points Per Million).
*   **Output:** A ranked list of all 20 Drivers and 10 Constructors containing:
    *   Name & Team
    *   Current Price (`Value`)
    *   Price Delta
    *   Global Ownership % (`SelectedPercentage`)
    *   Total Points (`OverallPpints`)
    *   AvgPPM

### Tool 2: `get_player_point_breakdown(player_id, gameweek)`
*   **Purpose:** Fetches the exact, official point ledger for a specific driver or constructor for a specific gameweek.
*   **Implementation:** 
    *   Hits the specific gameweek JSON feed.
    *   Extracts the player's `AdditionalStats` dictionary.
    *   If necessary, calculates the delta between Gameweek N and Gameweek N-1 to isolate the specific weekend's performance (since the feed provides cumulative stats).
*   **Output:** A detailed, human-readable ledger explaining exactly *why* a driver scored points (e.g., "Overtakes: 17pts, Q3 Finish: 4pts, Top 10 Race Finish: 9pts").

### Tool 3: `optimize_budget(current_budget, fixed_players)`
*   **Purpose:** Solves the Knapsack problem to find the mathematically optimal team composition within a given budget.
*   **Implementation:** 
    *   Uses a local optimization algorithm (e.g., `scipy.optimize.linprog` or `PuLP`) running on the MCP server.
    *   Takes the user's available budget (e.g., $105M) and a list of mandatory players (e.g., `["Max Verstappen", "McLaren"]`).
    *   Calculates the highest projected point lineup or highest expected value growth lineup based on historical averages and current prices.
*   **Output:** The optimal 5-Driver, 2-Constructor lineup, the total cost, and the remaining budget.

## Future Phases
*   **Phase 2:** Introduce F1 session authentication (via environment variables containing a session JWT extracted from the browser) to enable tools like `get_my_team()` and `get_league_standings(league_id)`.
