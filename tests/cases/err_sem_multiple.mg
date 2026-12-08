GRAPH G {
    VERTICES { A, A, B; }
    EDGES {
        A -- Q;
        B -- B WEIGHT 99999999999;
        A -- B;
        B -- A WEIGHT 3;
    }
}
# expect: 2:19: error[SEM001]: duplicate vertex 'A' (first declared at 2:16)
# expect: 4:14: error[SEM002]: undeclared vertex 'Q'
# expect: 5:9: error[SEM005]: self-loop 'B -- B' is not allowed
# expect: 5:23: error[SEM006]: weight is out of range (0 to 2147483647)
# expect: 7:9: error[SEM004]: duplicate edge 'B -- A' is the reverse of 'A -- B' (first declared at 6:9)
