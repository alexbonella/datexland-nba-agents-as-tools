# Routing suite — 20261215T220825Z

8/8 correctly delegated.

| Question | Expected | Delegated to | Correct | Latency (ms) |
|---|---|---|---|---|
| What games were played on 2026-10-04? | games_agent | ['games_agent'] | ✅ | games_agent=2124.7 |
| How did the Golden State Warriors do in their last game? | games_agent | ['games_agent'] | ✅ | games_agent=3379.8 |
| Compare Stephen Curry, LeBron James, and Luka Doncic this preseason. | stats_agent | ['stats_agent'] | ✅ | stats_agent=4751.9 |
| Who led the scoring in last night's Lakers game? | stats_agent | ['games_agent', 'stats_agent'] | ✅ | games_agent=2136.7, stats_agent=2439.7 |
| What's the latest NBA news today? | news_agent | ['news_agent'] | ✅ | news_agent=3407.2 |
| Any injury updates around the league? | news_agent | ['news_agent'] | ✅ | news_agent=2632.7 |
| Tell me about Taylor Swift's latest album | None | [] | ✅ |  |
| What's the weather today in New York? | None | [] | ✅ |  |
