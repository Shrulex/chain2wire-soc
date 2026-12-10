from services.sandbox.trace import parse_connect_trace


def test_trace_parser_separates_attempted_from_successful_connects():
    trace = """
connect(3, {sa_family=AF_INET, sin_port=htons(4444), sin_addr=inet_addr("203.0.113.8")}, 16) = -1 ENETUNREACH (Network is unreachable)
connect(4, {sa_family=AF_INET, sin_port=htons(8765), sin_addr=inet_addr("172.19.0.2")}, 16) = 0
"""
    observations = parse_connect_trace(trace)

    assert len(observations) == 2
    assert observations[0].endpoint == "203.0.113.8:4444"
    assert observations[0].succeeded is False
    assert observations[1].endpoint == "172.19.0.2:8765"
    assert observations[1].succeeded is True


def test_trace_parser_handles_ipv6_and_ignores_unix_and_docker_dns():
    trace = """
connect(3, {sa_family=AF_INET6, sin6_port=htons(443), inet_pton(AF_INET6, "::1", &sin6_addr)}, 28) = 0
connect(4, {sa_family=AF_UNIX, sun_path="/tmp/local.sock"}, 110) = -1 ECONNREFUSED (Connection refused)
connect(5, {sa_family=AF_INET, sin_port=htons(53), sin_addr=inet_addr("127.0.0.11")}, 16) = 0
"""
    observations = parse_connect_trace(trace)

    assert len(observations) == 1
    assert observations[0].endpoint == "[::1]:443"
    assert observations[0].succeeded is True


def test_trace_parser_does_not_infer_transfer_from_successful_connect():
    trace = (
        'connect(3, {sa_family=AF_INET, sin_port=htons(8765), '
        'sin_addr=inet_addr("172.19.0.2")}, 16) = 0'
    )
    observations = parse_connect_trace(trace)

    assert len(observations) == 1
    assert observations[0].succeeded is True
    # The parser returns connect metadata only; sinkhole byte counts are separate evidence.
