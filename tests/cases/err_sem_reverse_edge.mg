GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B;
        B -- A;
    }
}
# expect: 5:9: error[SEM004]: duplicate edge 'B -- A' is the reverse of 'A -- B' (first declared at 4:9)
