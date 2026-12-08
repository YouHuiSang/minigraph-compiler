GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B WEIGHT 1;
        A -- B WEIGHT 2;
    }
}
# expect: 5:9: error[SEM003]: duplicate edge 'A -- B' (first declared at 4:9)
