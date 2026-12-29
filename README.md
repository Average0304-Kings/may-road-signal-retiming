# May Rd / Denbigh Ave signal retiming study (SUMO)

A student traffic-simulation project: can a signal change shorten the long wait for the **right turn from May Rd (from the south-west) into Denbigh Ave**, Mt Roskill, Auckland, without making the other movements worse?

This is an independent study, not an Auckland Transport analysis.

## Problem

The right turn into Denbigh Ave has a protected right-turn lane (about 39 m, fits roughly 6 cars) and a red/green arrow. At busy times the queue fills the lane and backs into the shared straight-and-right lane, blocking straight traffic behind it. The lane cannot realistically be lengthened (a raised median and an opposing straight movement prevent it), so this study tests **signal-only** changes.

## Method

- Network built in SUMO 1.29 (netedit) from the real layout, with the 39 m right-turn lane.
- Signal plan from video: 90 s cycle, right arrow about 20 s, amber about 4 s. Other phase lengths are assumptions.
- Demand from a 5-minute hand count of the video (2:00 to 7:00): SW right 18, SW straight 16, SW left 5, NE (opposing) straight 29, NE right 10, NE left 0. The opposing right turns go on the same arrow as the SW right turns. Most opposing straight cars (assumed 70%) use the straight-only lane and the rest use the lane shared with left turns. The NE approach is modelled as three lanes over the last 13 m (matching an aerial photo measurement of about 14 m) with two lanes upstream (an estimate from the same photo).
- Counts are scaled to 1.0x, 1.5x ("busy period", assumed) and 2.0x.
- 6 signal options x 3 traffic levels x 10 random seeds, 1 hour each, first 5 minutes ignored.
- Measures: average wait and time lost per movement, queue in the turn lane, and how often the queue spills into the straight lane.

## Options tested

| Option | Idea |
|---|---|
| baseline | Measured 90 s plan |
| arrow_plus8 | Fixed right arrow +8 s (98 s cycle) |
| arrow_swap8 | +8 s arrow taken from the May Rd through green |
| arrow_first | Right arrow before the through phase |
| arrow_adaptive (**Adaptive 30s**) | Arrow 14-30 s, extends while cars are waiting |
| arrow_adaptive24 (**Adaptive 24s**) | As above, capped at 24 s |

## Results (busy period, 1.5x traffic, mean wait in seconds)

| Option | Right turn | May Rd straight | May Rd left | Opposing straight | Spillback |
|---|---|---|---|---|---|
| Baseline | 61 | 52 | 41 | 64 | 9.6% |
| **Adaptive 30s** | **47** | **45** | **35** | **63** | **7.6%** |
| Adaptive 24s | 53 | 46 | 37 | 64 | 8.9% |
| Fixed +8 s arrow | 38 | 48 | 39 | 78 | 5.1% |
| Swap 8 s | 31 | 52 | 44 | 89 | 4.5% |
| Arrow first | 71 | 35 | 30 | 54 | 1.4% |

At normal traffic (1.0x) the adaptive options are within a couple of seconds of the baseline, because they only act when queues build.

![Right-turn wait by option and traffic level](results/charts/1_right_turn_wait.png)
![Change in wait for each movement](results/charts/2_who_pays.png)
![How often the queue blocks the through lane](results/charts/3_spillback.png)

## Conclusion

- The long right-turn wait is real: about a minute at busy times, with the queue blocking the straight lane about 10% of the time.
- **Recommended: Adaptive 30s (right arrow 14 to 30 s).** At peak the right-turn wait falls about 23% (61 s to 47 s), the straight and left movements behind it improve by 6 to 7 s, and the opposing road does not wait longer (change of about -1 s, within the error of the simulation).
- Adaptive 24s is the cautious version: right-turn wait falls about 13% and nothing else gets worse.
- The fixed +8 s arrow helps right-turners more (38 s) but costs the opposing road about 14 s, all day. Swapping time out of the through green, or putting the arrow first, either hurt the opposing road badly or make the right turn worse.
- An earlier version of the model, with a simpler opposing approach, showed a clear cost to the opposing road. That cost disappeared once the approach had two lanes upstream, so the opposing-road result depends on that geometry and should be rechecked against the real lane layout.

## Limits

- Demand is from a 5-minute count taken in school holidays; "busy period" (+50%) is an assumption.
- The NE left turn was not seen in the count (0), and the side streets (Stoddard and Denbigh approaches) are not modelled.
- The opposing (NE) approach lanes are estimated from an aerial photo (three lanes over the last 14 m, about two lanes upstream); the 70/30 lane split for straight cars is an assumption.
- Signal logic is a simplified SUMO actuated plan, not the real SCATS controller.

## Reproduce

```
pip install matplotlib numpy pandas imageio imageio-ffmpeg
python scripts\run_scenarios.py --seeds 10
python scripts\make_charts.py
python scripts\make_linkedin_cards.py
python scripts\make_video.py
```
Requires SUMO 1.29 on your PATH. Raw footage is not included.

To watch the two plans in the SUMO viewer (run each in its own window):

```
sumo-gui -c baseline.sumocfg
sumo-gui -c adaptive.sumocfg
```
 
Video: [Baseline vs Adaptive 30s in the SUMO viewer](results/video/May_Road_SUMO_side_by_side_40s.mp4) 
