# Methodology

How NBA Identity Lab turns team statistics into identities, and why. The machine-readable version
is [`config/methodology.yaml`](../config/methodology.yaml); validated decisions are logged in
[DECISIONS.md](DECISIONS.md). Status: **phase 2, in progress**: dimensions are added one at a time.

## Framework

1. **Metrics.** Each metric is read from a staging table and tagged **style** (what a team does),
   **performance** (how well it does it) or **context** (the team's situation, e.g. its roster).
   Style and performance are never mixed (decision #2); context is shown, never scored (#19).
2. **Season-relative scores.** Each metric becomes a z-score within its season:
   `(team value - season mean) / season standard deviation`. A team is only ever compared with the
   teams of the same season, because the league changes fast: the share of shots taken from three
   went from 28.5% in 2015-16 to 43.0% in 2026-27 (decision #10).
3. **Two scores per dimension.** A **style score** and a **performance score**, each a weighted mean
   of z-scores, with weights written in the YAML (relative: `{a: 1, b: 1}` means equal weights).
   A sign of -1 flips a metric whose high values mean "less of the trait".
   Volume metrics are expressed **per 100 possessions**; for player-tracking tables, possessions are
   prorated to the games the cameras actually covered (tracking misses 1-3 games for some teams).
   **Facets.** When a dimension's traits point in different directions (a three-point offense is
   not "more offensive" than a rim offense, it is different), its style is split into **facets**,
   each scored separately and never merged (decision #16).
4. **Display.** Scores are shown as percentiles within the season ("runs more than 85% of the league").
5. **Evidence.** Metrics that would double count, or add little, are not scored but are shown next to
   the result, so that every score can be justified with concrete numbers.

Rules enforced when the YAML is loaded: weights are positive, every metric exists and
reads a known table, a style score only uses style metrics (and the same for performance), a
metric is never both scored and evidence, and **a metric is scored in one dimension only** (scoring
it twice would make two dimensions correlate artificially).

Metrics that combine several tables (ratios across tables, half-court efficiency) are computed once
in SQL into `staging.team_derived` (`src/nba_identity_lab/warehouse/derived.py`), then referenced
like any other column.

## How the engine applies it

- **z-scores** use the season's mean and **sample** standard deviation over the teams with a value.
- **Percentile** = share of the *other* teams of the season below the team, ties counting half,
  from 0 (lowest) to 100 (highest).
- A score is the weighted mean of sign x z-score of its metrics. Because correlated metrics are
  averaged, a composite score is not itself a z-score: it is only read through its percentile.
- **A score needs all its inputs.** If one metric is missing for a team-season, the score is left
  empty rather than computed from part of its inputs (decision #21). In practice: Physicality's style
  in 2015-16 (no hustle data) and Continuity in 2015-16 (no previous season ingested).
- Data a source cannot be trusted with is never scored: hustle before 2016-17.

## Dimensions

### Pace & Transition

*How fast does the team play, and how much does it run?*

| Role | Metric | Weight | Why |
|---|---|---|---|
| Style | Pace | 50% | The tempo of the game |
| Style | Transition frequency | 50% | Running after stops and turnovers: a different trait from tempo (r = 0.67) |
| Performance | Transition efficiency (points per possession) | 100% | How well the team runs (r = 0.49 with net rating) |
| Evidence | Fast-break points share | - | r = 0.77 with transition frequency: scoring both would count the same thing twice |
| Evidence | Offensive speed (tracking) | - | Little new information; tracking misses a few games |

Correlations: within-season z-scores, 2016-17 to 2025-26.

What the data showed (2025-26):

- **Style and performance diverge.** Oklahoma City runs the least (16.1% of possessions) but is the
  most efficient when it does (1.21 points per possession) and has the best net rating (+11.1).
  Chicago runs a lot (23.4%) and loses (-5.3).
- **Tempo and transition are different traits.** Toronto plays at an average pace (99.2) but is
  third in transition frequency (22.5%).
- **Identities are current.** A team's pace correlates only about 0.5 with its pace the next season,
  which supports profiles built on the current season only (decision #8).

Defending the transition belongs to **Defensive Identity**.

### Ball Movement

*Does the ball move, or does it stick?*

| Role | Metric | Weight | Why |
|---|---|---|---|
| Style | Passes per 100 possessions | 1/3 | The direct measure of circulation |
| Style | Potential assists per 100 possessions | 1/3 | Passes leading to a shot, **made or missed** |
| Style | Seconds per touch (inverted) | 1/3 | Does the ball stick in one player's hands? |
| Performance | Turnover rate (inverted) | 1/2 | Moving the ball without losing it (r = -0.39 with net rating) |
| Performance | Assists per pass | 1/2 | Passes that actually create baskets (r = 0.42 with net rating) |
| Evidence | Assisted field goals share | - | The classic indicator, but **contaminated by shooting**: a team that passes well to poor shooters gets few assists. r = 0.82 with potential assists |
| Evidence | Dribbles per touch | - | r = 0.89 with seconds per touch: same information |
| Evidence | Isolation frequency | - | Scored in Offensive Identity only, so the two dimensions stay distinct |

What the data showed (2025-26): Golden State makes the most passes (337 per 100 possessions) with
a net rating of -0.5; Oklahoma City makes some of the fewest (261) and has the best net rating
(+11.1). Ball movement is a style, not a quality.

Passes, potential assists and seconds per touch come from player tracking: per-100 values use the
possessions of the games the cameras covered.

### Physicality & Rebounding

*Does the team win the physical battle and the glass?*

| Role | Metric | Weight | Why |
|---|---|---|---|
| Style | Offensive rebounding % | 1/3 | Crashing the glass is a **choice** (versus getting back on defense): r = 0.10 with net rating |
| Style | Free-throw rate | 1/3 | Seeking contact. Scored here only, not in Offensive Identity |
| Style | Screen assists per 100 possessions | 1/3 | Physical screening; stable year to year (r = 0.59) |
| Performance | Defensive rebounding % | 1 | Every team tries to secure it: it is **execution** (r = 0.34 with net rating) |
| Evidence | Offensive rebound chances | - | r = 0.87 with offensive rebounding % |
| Evidence | Box-outs per 100 possessions | - | Unstable year to year (r = 0.28): hustle data is fragile |
| Evidence | Loose balls recovered per 100 possessions | - | Hustle data, shown for context |

**A heterogeneous dimension.** Its three style facets are almost independent of each other
(|r| <= 0.17): two teams can get the same score for different reasons (one crashes the glass, the
other draws fouls). The app will show each facet next to the score.

What the data showed (2025-26): Houston grabs 38.8% of its offensive rebound chances, Oklahoma City
(best net rating) only 26.4%.

Hustle metrics (screen assists, box-outs, loose balls) exist from 2016-17 only. Paint scoring
belongs to Offensive Identity (shot diet).

### Offensive Identity

*Where does the team shoot from, and how does it create its shots?*

Shot shares compete for the same attempts: when one rises, the others fall. Adding them up would
produce a number without meaning, so this dimension has **several style facets, never merged**.

| Role | Metric | Weight | Why |
|---|---|---|---|
| Style, facet **Three-point volume** | Three-point rate | 1 | Stable year to year (r = 0.73) |
| Style, facet **Rim pressure** | Rim rate | 1 | Attempts, not points: independent of shooting. Unrelated to three-point rate (r = -0.18) |
| Style, facet **Shot creation** | Isolation frequency | 1/2 | One-on-one creation (r = 0.71 year to year) |
| Style, facet **Shot creation** | Pull-up share | 1/2 | Shots off the dribble; r = 0.44 with isolation |
| Performance | Half-court efficiency | 1 | Points per 100 possessions outside transition: transition is already scored in Pace & Transition. r = 0.83 with net rating |
| Evidence | Mid-range rate | - | The complement of the two shot facets; the most stable offensive trait (r = 0.79) |
| Evidence | Offensive rating | - | r = 0.97 with half-court efficiency; the number everyone knows |
| Evidence | Effective field-goal % | - | r = 0.82 with offensive rating |
| Evidence | Paint points share | - | Counts points, so depends on shooting; r = 0.65 with rim rate |
| Evidence | Pick-and-roll frequency, drives | - | Weakly tied to either facet |

High *Three-point volume* / *Rim pressure* = takes a large share of its shots from three / at the
rim. High *Shot creation* = creates in one-on-one; low = through the system.

**Why two shot facets, not one (decision #22).** The first version had a single *Shot profile*
facet (three + rim - mid-range). Computed on real teams, it gave Boston 2025-26 the 10th percentile
although Boston takes 46.7% of its shots from three: Boston rarely attacks the rim (21%). Shooting
from three and attacking the rim are two different strategies, almost unrelated (r = -0.18), so
averaging them produced misleading scores.

What the data showed (2025-26):

- **Two facets, not one.** Golden State (49.7% of attempts from three) and Boston (46.7%) share a
  shot profile but create in opposite ways: Golden State through the system (5.5% isolations, 20%
  pull-ups), Boston one-on-one (9.6% isolations, 32% pull-ups).
- **Shot profile is not quality.** Detroit shoots few threes (34.5%) but attacks the rim (34%) with
  a +8.4 net rating; Sacramento takes the most mid-range shots (16%) with a -9.7 net rating.

Half-court efficiency is an approximation: it subtracts Synergy's transition points and
possessions from NBA.com's totals, and the two sources count possessions slightly differently.
League-wide it stays close to the offensive rating (2025-26: 115.1 vs 114.8), and it is only used
relative to the season, so the approximation does not bias comparisons between teams.

Archetypes (phase 3) can combine the facets (offense), e.g. "three-point, system-created" (Golden State)
versus "three-point, one-on-one" (Boston).

### Defensive Identity

*What does the defense give up, and how much risk does it take?*

Like the offense, the defense has two directions: its **scheme** (protect the paint or run shooters
off the line) and the **risk** it takes. Two facets, never merged.

| Role | Metric | Weight | Why |
|---|---|---|---|
| Style, facet **Shot profile allowed** | Threes allowed (share of opponents' attempts) | 1/2 | A scheme choice: unrelated to winning (r = -0.03), stable (0.74) |
| Style, facet **Shot profile allowed** | Rim attempts allowed (inverted) | 1/2 | Opposite of threes allowed (r = -0.32). Partly execution (r = -0.33 with net rating), at the edge of the alert threshold |
| Style, facet **Pressure** | Forced turnovers | 1/2 | Risk-taking; almost unrelated to winning (r = 0.10) |
| Style, facet **Pressure** | Free throws allowed | 1/2 | Pressure defenses also foul more (r = 0.41 with forced turnovers) |
| Performance | Defensive rating (inverted) | 1 | Points allowed per 100 possessions, **transition defense included** (r = -0.79 with net rating) |
| Evidence | Mid-range attempts allowed | - | Pushing opponents to mid-range is mostly execution (r = 0.34), and the most stable trait (0.91) |
| Evidence | Deflections | - | r = 0.83 with forced turnovers; hustle data from 2016-17 only |
| Evidence | Blocks | - | Rim protection, partly execution (r = 0.31) |
| Evidence | Transition allowed, transition defense efficiency | - | Frequency is partly caused by the team's own offense (turnovers, offensive rebounding); efficiency is unstable (r = 0.33 year to year) |
| Evidence | Half-court defensive rating | - | r = 0.97 with defensive rating |

High *Shot profile allowed* = protects the paint and concedes threes; low = runs shooters off the
line and concedes the rim. High *Pressure* = aggressive, gambling defense; low = cautious.

**Transition defense** is part of the performance score through the defensive rating, and is shown
explicitly as evidence. Unlike the offense there is no double counting to avoid: Pace & Transition
only scores the team's own offensive transition.

What the data showed:

- **Two good defenses, opposite schemes (2025-26).** Boston lets opponents shoot threes (45% of
  their attempts) but closes the rim (21%); Minnesota does the opposite (38% threes, 31% rim). Their
  defensive ratings are almost equal: 111.7 and 112.5.
- **Pressure is not quality (2026-27).** San Antonio has the best defense (107.5) while fouling very
  little (0.214 free throws per opponent attempt); the Lakers force many turnovers (18%) for an
  average defense (112.1).

### Team Structure (context dimension)

*What does the roster look like?*

**Team Structure is a context dimension, not a playing identity** (decision #19). Its metrics
mostly reflect the team's **situation** rather than a way of playing: losing teams spread minutes
across many young players (rebuilding, injuries), good teams lean on their stars, who are often
veterans. Concentration is linked to winning (r = 0.61) and unstable (0.35 year to year) for that
reason, not because it is a performance.

So Team Structure has **no score and no role in style archetypes**: three indicators are shown one
by one, as percentiles within the season. They may feed **context badges** clearly labelled as
such (e.g. "Young roster", "Reshuffled roster").

| Role | Metric | Why |
|---|---|---|
| Indicator **Concentration** | Usage concentration | Herfindahl index of plays (FGA + 0.44 x FTA + TOV): shared (low) to star-driven (high) |
| Indicator **Experience** | Minutes-weighted age | Young (low) to veteran (high); the most stable structure metric (r = 0.69) |
| Indicator **Continuity** | Share of minutes from returning players | Reshuffled (low) to stable (high); changes by nature (r = 0.15 year to year) |
| Evidence | Top-two shot share | r = 0.91 with usage concentration |
| Evidence | Top player's share of plays | The star's own load (r = 0.81 with usage concentration) |
| Evidence | Rotation depth, bench minutes | r = -0.86 / -0.87 with usage concentration; unstable (0.25 / 0.31) |

**Data.** Indicators are computed from per-team player stats (`player_team_base`): a player traded
mid-season counts only for the games he played for each team. Season totals per player
(`player_base`) credit his whole season to his last team, which distorted up to 40% of a team's
minutes (10% on average). A quality check verifies that per-team player minutes add up to five
players for every team minute.

What the data showed (2025-26, per-team stats): Memphis, Washington and Brooklyn used the
equivalent of 16 to 19 players, with an average age of 24-25 and net ratings from -6 to -12;
Houston and Boston gave 34-36% of their shots to their top two shooters, used the equivalent of
10-11 players, and had net ratings of +5.4 and +8.3. Golden State shows that context is not destiny:
a veteran, stable roster (29.2 years, 81% continuity) that still shares the ball widely.

## Archetypes and badges

Labels come from `config/methodology.yaml`, applied to percentiles within the season (decisions
#5, #23, #30). Archetypes read **style only**: the YAML refuses an axis that is a performance or
context score.

### Archetypes

Each team gets an **offensive** and a **defensive** archetype. Each archetype is a **profile**:
target percentiles on the style axes that define it. A team gets the **closest profile**
(root-mean-square gap on that profile's axes; *match* = 100 - gap) and the runner-up is kept.
**Balanced** is only for teams with no marked trait: every axis of the family inside the neutral
band (30-70 on offense, 35-65 on defense). The profiles come from an exploration of the 2016-17 to
2026-27 style percentiles (k-means, seven offensive families), then named and rounded; the
clustering never assigns a label itself. Shares are over 2015-16 to 2026-27.

| Offensive archetype | Profile (target percentiles) | Share |
|---|---|---|
| Bully Ball | Physicality 80, Rim pressure 80, Three-point volume 20 | 12% |
| Run & Move | Pace 80, Ball movement 78, Shot creation 20, Physicality 25 | 19% |
| Heliocentric | Ball movement 15, Shot creation 80, Physicality 75, Pace 30 | 10% |
| Five-Out Motion | Ball movement 70, Three-point volume 72, Pace 25 | 18% |
| Pull-Up Shooters | Shot creation 76, Three-point volume 76, Rim pressure 20 | 14% |
| Mid-Range Maestros | Three-point volume 15, Rim pressure 30, Shot creation 60 | 17% |
| Downhill Attack | Pace 80, Rim pressure 75, Shot creation 65, Ball movement 25 | 11% |
| Balanced | every axis within 30-70 | < 1% |

| Defensive archetype | Profile (target percentiles) | Share |
|---|---|---|
| Swarming Paint | Shot profile allowed 75, Pressure 75 | 24% |
| Drop & Contain | Shot profile allowed 75, Pressure 25 | 23% |
| Perimeter Havoc | Shot profile allowed 25, Pressure 75 | 23% |
| Stay-Home Perimeter | Shot profile allowed 25, Pressure 25 | 23% |
| Balanced | both axes within 35-65 | 7% |

The median match is 84; no team is below 60. Example: Houston 2026-27 is *Bully Ball* (match 89:
physicality 97 for a target of 80, rim pressure 72 for 80, three-point volume 14 for 20).

### Badges

| Family | Trigger | Badges (high / low) |
|---|---|---|
| **Style** (neutral) | style score >= 85th or <= 15th percentile | Track Meet / Half-Court Grinders; Pass-Happy / Ball-Dominant; Bruisers / Finesse; Arc Addicts / Arc-Averse; Rim Hunters / Perimeter-Oriented; Iso-Heavy / System-Built; Paint Protectors / Perimeter Chasers; Havoc / Disciplined |
| **Strengths and weaknesses** | performance score >= 80th or <= 20th percentile | Elite / Struggling: Transition Offense, Passing Efficiency, Defensive Rebounding, Half-Court Offense, Defense |
| **Roster context** | context indicator >= 85th or <= 15th percentile | Star-Driven / Egalitarian; Veteran Core / Young Roster; Stable Core / Reshuffled |

Every archetype and badge is stored with the percentiles that produced it (`marts.archetypes`:
match, runner-up, evidence; `marts.badges`: percentile and threshold).

## Confidence

How much can a profile after ~20 games be trusted? Measured, not assumed (decisions #25, #26).

**Reliability curves.** For every completed season since 2016-17, the stats were downloaded as they
stood when the median team had played 10, 20, 30 and 41 games. The reliability of a score after N
games is the correlation, over all team-seasons, between its value after N games and at the end of
the season (within-season z-scores, so seasons are comparable).

Synergy play types have no date filter: their values after N games are **simulated** (end-of-season
value plus the sampling noise of fewer possessions). Checked on the three-point rate, where both are
possible, sampling noise alone was too optimistic (0.97 predicted vs 0.89 observed at 20 games):
teams really change during a season (trades, injuries, adjustments). The noise is therefore inflated
by the factor that makes the model match reality (x3.2 at 10 games to x5.9 at 41), stored in
`marts.noise_model_check`. Half-court metrics use the offensive / defensive rating as proxy (r = 0.97).

| Score | 10 games | 20 games | 30 games | 41 games |
|---|---|---|---|---|
| Style: shot creation | 0.86 | 0.92 | 0.95 | 0.96 |
| Style: pace & transition | 0.82 | 0.89 | 0.93 | 0.95 |
| Style: three-point volume | 0.83 | 0.89 | 0.92 | 0.95 |
| Style: ball movement | 0.80 | 0.88 | 0.92 | 0.95 |
| Style: rim pressure | 0.74 | 0.83 | 0.90 | 0.94 |
| Style: defensive pressure | 0.65 | 0.80 | 0.87 | 0.92 |
| Style: physicality | 0.68 | 0.78 | 0.86 | 0.89 |
| Style: shot profile allowed | 0.63 | 0.77 | 0.86 | 0.91 |
| Performance: ball movement | 0.68 | 0.80 | 0.89 | 0.92 |
| Performance: offense | 0.62 | 0.76 | 0.83 | 0.88 |
| Performance: defense | 0.58 | 0.73 | 0.81 | 0.86 |
| Performance: defensive rebounding | 0.55 | 0.70 | 0.77 | 0.85 |
| Performance: transition efficiency | 0.32 | 0.40 | 0.48 | 0.56 |
| Context: experience | 0.94 | 0.96 | 0.97 | 0.98 |
| Context: continuity | 0.76 | 0.79 | 0.81 | 0.83 |
| Context: usage concentration | 0.52 | 0.63 | 0.72 | 0.79 |

**The main finding: identity is readable early, quality much later.** After 20 games, style scores
are already reliable (0.77-0.92); performance scores much less (0.70-0.80); transition efficiency is
mostly noise even at mid-season (0.56).

**Levels.** The reliability of a score for a team of the current season is read on its curve at the
team's games played (linear interpolation; 1 at the end of the season): **high** >= 0.85,
**medium** 0.70-0.85, **low** < 0.70 (`marts.confidence`). Completed seasons are final.

**No shrinkage.** Pulling early scores toward the league mean (r x z) was considered and rejected:
every team has played about as many games, so all scores of a season would shrink in the same
proportion and **no percentile, archetype or badge would change**. Confidence is displayed instead.

**Provisional labels.** An archetype or badge resting on a low-confidence score is marked
*provisional* (`provisional` column of `marts.archetypes` and `marts.badges`), e.g. "Elite Transition
Offense (provisional)". Transition efficiency stays the performance of Pace & Transition: it is
honest that it is usually shown with low or medium confidence.
