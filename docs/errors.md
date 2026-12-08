# MiniGraph error codes

Every error is printed on stderr as one line, and the compiler exits with code 2:

```
FILE:LINE:COL: error[CODE]: message
FILE: error[IO001]: cannot read file: <OS reason>        (IO001 has no line:col)
```

- Lines and columns start at 1. Columns count characters; a tab or `\r` is 1 column.
- The lexer and the parser stop at the first error. A parser error points at the unexpected token.
- Semantic analysis reports every error it finds, sorted by position. If there is any error, no IR is generated.

| Code | Phase | Situation | Example input | Message | Position |
|---|---|---|---|---|---|
| IO001 | input | The file cannot be opened | missing path, a directory | `cannot read file: No such file or directory` | — |
| LEX001 | lexer | A character no token pattern matches | `A @ B;`, `서울`, `WEIGHT -3`, `"3"` | `unexpected character '@'` (unprintable characters are written as `U+0000`, with no quotes) | that character |
| LEX002 | lexer | The file is not valid UTF-8 (a leading BOM is removed first) | binary file | `file is not valid UTF-8 text` | first bad byte; the column counts **bytes** from the start of the line |
| PAR001 | parser | Missing `;` | `A -- B }` | `expected WEIGHT or SEMICOLON, found RBRACE '}'` | the unexpected token |
| PAR001 | parser | Missing `}` | last `}` missing | `expected RBRACE, found end of file` | |
| PAR001 | parser | Unsupported edge operator | `A -> B;` | `expected EDGE, found ARROW '->'` | |
| PAR001 | parser | Decimal weight | `WEIGHT 1.5` | `expected NUMBER, found DECIMAL '1.5'` | |
| PAR001 | parser | No vertices (S8) | `VERTICES { }` | `expected ID, found RBRACE '}'` | |
| PAR001 | parser | Trailing comma | `VERTICES { A, B,; }` | `expected ID, found SEMICOLON ';'` | |
| PAR001 | parser | Empty file | (no content) | `expected GRAPH, found end of file` | |
| SEM001 | semantic | Vertex declared twice | `VERTICES { A, A; }` | `duplicate vertex 'A' (first declared at 2:16)` | the second (duplicate) vertex ID |
| SEM002 | semantic | Edge uses an undeclared vertex | `A -- Z;` | `undeclared vertex 'Z'` | that undeclared ID |
| SEM003 | semantic | The same edge again | `A -- B;` twice | `duplicate edge 'A -- B' (first declared at 5:9)` | source ID of the later edge |
| SEM004 | semantic | The same edge reversed | `A -- B; B -- A;` | `duplicate edge 'B -- A' is the reverse of 'A -- B' (first declared at 5:9)` | source ID of the later edge |
| SEM005 | semantic | Self-loop | `A -- A;` | `self-loop 'A -- A' is not allowed` | source ID of the edge |
| SEM006 | semantic | Weight above 2147483647 | `WEIGHT 99999999999` | `weight is out of range (0 to 2147483647)` | the weight number |

## Semantic details (spec 6)

- Each edge is checked in the order S2 → S6 → S5 → S3/S4.
- Weights are not compared for duplicates: `A -- B WEIGHT 1;` and `A -- B WEIGHT 2;` are duplicates.
- Edges with an undeclared endpoint or a self-loop are left out of the duplicate check. `Z -- Z` (Z undeclared) gives two SEM002 errors and no SEM005.
- An edge with a SEM006 error still takes part in the duplicate check.
- A duplicate vertex is not added to the symbol table again. Edges that use that name are valid.
- If the same edge appears three or more times, each repeat is an error that points at the **first** edge.
- Weights: leading zeros are removed first. If more than 10 digits remain, SEM006 is reported without converting to an integer. `007` is valid (value 7).
