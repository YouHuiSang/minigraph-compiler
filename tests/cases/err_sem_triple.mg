GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B;
        B -- A;
        A -- B WEIGHT 5;
    }
}
# expect: 5:9: error[SEM004]: duplicate edge 'B -- A' is the reverse of 'A -- B' (first declared at 4:9)
# expect: 6:9: error[SEM003]: duplicate edge 'A -- B' (first declared at 4:9)
