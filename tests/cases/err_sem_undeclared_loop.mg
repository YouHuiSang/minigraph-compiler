GRAPH G {
    VERTICES { A; }
    EDGES {
        Z -- Z;
    }
}
# expect: 4:9: error[SEM002]: undeclared vertex 'Z'
# expect: 4:14: error[SEM002]: undeclared vertex 'Z'
