# Paper lessons

One paper per unit of the programme, read for the question that unit asks. Each paper in `lessons.yaml` names its unit, why it is read there, and what later work it feeds. `studio sync check` refuses a paper without all three, so no paper is read for its own sake.

| Lesson | Paper | Unit | Feeds |
|---|---|---|---|
| 1 | MPPI | 3, control | TD-MPC2 in unit 9, Nav2 on Horizon |
| 2 | DAgger | 4, demonstrations | ACT in unit 5 |
| 3 | ACT | 5, imitation learning | the comparison in unit 8 |
| 4 | RT-2 and SmolVLA | 7, VLAs | the comparison in unit 8 |
| 5 | Robot learning as an empirical science | 8, the comparison | every later result |
| 6 | TD-MPC2 | 9, world models | SmolWAM in unit 10 |
| 7 | SmolWAM | 10, world-action models | WAM on the SO-101 in unit 11 |
| 8 | RoboCasa365 | 12, mobile manipulation | the year goal |

Diffusion Policy stays a reading inside unit 5 (lesson 3, optional), not a lesson of its own.

Each lesson runs with the tutor in Study Studio, in seven steps (why here, predict, read, explain, check, implement, questions). The implementation itself is an exercise of the unit, written by you. `progress.md` is the tutor's memory between sessions.
