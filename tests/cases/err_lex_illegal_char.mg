GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A @ B;
    }
}
# expect: 4:11: error[LEX001]: unexpected character '@'
