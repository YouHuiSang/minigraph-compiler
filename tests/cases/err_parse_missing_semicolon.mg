GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B }
    }
}
# expect: 4:16: error[PAR001]: expected WEIGHT or SEMICOLON, found RBRACE '}'
