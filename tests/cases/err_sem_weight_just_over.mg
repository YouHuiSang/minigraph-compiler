GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B WEIGHT 0000002147483648;
    }
}
# expect: 4:23: error[SEM006]: weight is out of range (0 to 2147483647)
