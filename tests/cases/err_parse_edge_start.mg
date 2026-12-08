GRAPH G {
    VERTICES { A, B; }
    EDGES {
        3 -- B;
    }
}
# expect: 4:9: error[PAR001]: expected ID or RBRACE, found NUMBER '3'
