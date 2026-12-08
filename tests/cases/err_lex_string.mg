GRAPH G {
    VERTICES { A, B; }
    EDGES {
        A -- B WEIGHT "3";
    }
}
# expect: 4:23: error[LEX001]: unexpected character '"'
