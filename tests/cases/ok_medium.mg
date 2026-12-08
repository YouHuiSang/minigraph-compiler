# 주석 안에는 한글도 쓸 수 있다
GRAPH city_map {
    VERTICES { Seoul, Busan, gwangju, _depot, node_2,
               DIRECTED, graph, GRAPHX, WEIGHTS; }
    EDGES {
        Seoul -- Busan WEIGHT 325;   # 서울-부산
        gwangju -- Seoul WEIGHT 268;
        _depot -- node_2 WEIGHT 0;   # zero is allowed
        node_2 -- Busan WEIGHT 007;  # leading zeros: value 7
        DIRECTED -- graph;           # these are IDs, not keywords
        GRAPHX -- WEIGHTS WEIGHT 2147483647;
    }
}
# expect: ok
