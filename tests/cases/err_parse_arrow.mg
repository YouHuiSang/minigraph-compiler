GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -> B;
    }
}
# expect: 4:11: error[PAR001]: expected EDGE, found ARROW '->'
