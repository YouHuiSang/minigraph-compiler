GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- A;
    }
}
# expect: 4:9: error[SEM005]: self-loop 'A -- A' is not allowed
