GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B WEIGHT 99999999999;
        A -- B;
    }
}
# expect: 4:23: error[SEM006]: weight is out of range (0 to 2147483647)
# expect: 5:9: error[SEM003]: duplicate edge 'A -- B' (first declared at 4:9)
