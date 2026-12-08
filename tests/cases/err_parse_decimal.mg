GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B WEIGHT 1.5;
    }
}
# expect: 4:23: error[PAR001]: expected NUMBER, found DECIMAL '1.5'
