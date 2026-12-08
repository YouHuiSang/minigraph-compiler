# Demo script (10 min)

Open before your turn: a terminal in the repo, the GitHub page, and the `docs/` folder.

| Time | Command | What to say |
|---|---|---|
| 0–1 | `cat tests/golden/example.mg` | MiniGraph describes undirected graphs: vertices, edges, optional weights |
| 1–2 | `./run.sh --phase lex tests/golden/example.mg` | each token: line:col, kind, text; EOF at the end |
| 2–4 | `./run.sh --phase parse tests/cases/ok_medium.mg` | no operator precedence, so show nesting: Graph → Vertices / Edges → Edge → src/dst/weight; `weight: 007` is kept as written |
| 4–6 | show `docs/errors.md`, then three bad programs (below) | one line each: file:line:col: error[CODE]: message |
| 6–8 | `./run.sh --phase ir tests/golden/example.mg` | explain `EDGE 0 1 3`: names → numbers, default weight filled in, counts in GRAPH_END |
| 8–9 | `./run.sh --phase ir their.src; echo $?` | the professor's file |

## Three cases per phase (easy / medium / error)

| Phase | Easy | Medium | Error |
|---|---|---|---|
| lex | `ok_single_vertex.mg` | `ok_tabs_crlf.mg` | `err_lex_negative_weight.mg` |
| parse | `ok_single_vertex.mg` | `ok_medium.mg` | `err_parse_arrow.mg` |
| sema | `golden/example.mg` | `ok_medium.mg` | `err_sem_multiple.mg` (5 errors at once) |
| ir | `golden/example.mg` | `ok_medium.mg` (+ `--json`) | `err_sem_reverse_edge.mg` |

## Robustness check (the night before)

```
: > empty.src;                          ./run.sh --phase ir empty.src;   echo $?   # 2
head -c 64 /dev/urandom > garbage.src;  ./run.sh --phase ir garbage.src; echo $?   # 2
python3 -m unittest discover -s tests
python3 tests/fuzz.py                                      # 24,000 inputs: 0 internal errors
```
