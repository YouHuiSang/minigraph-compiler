GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B;
        A -- Z;
    }
}
# expect: 5:14: error[SEM002]: undeclared vertex 'Z'
