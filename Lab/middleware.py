import time
import logging
from collections import Counter
from django.db import connection


logger = logging.getLogger("db")


class QueryLoggingMiddleware:
    """
    Logs per-request SQL metrics:
    - total queries executed
    - total SQL time
    - repeated identical queries (N+1 indicator)

    Works when DEBUG=True (uses connection.queries).
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_index = len(getattr(connection, "queries", []))
        t0 = time.perf_counter()

        response = self.get_response(request)

        t1 = time.perf_counter()
        elapsed = (t1 - t0) * 1000.0  # ms

        # Only available when DEBUG=True
        queries = getattr(connection, "queries", [])[start_index:]
        total_queries = len(queries)
        total_sql_time_ms = sum(float(q.get("time", 0)) * 1000.0 for q in queries)

        # Detect repeated SQL strings (indicative of N+1)
        sql_texts = [q.get("sql", "") for q in queries]
        repeats = Counter(sql_texts)
        repeated = {sql: cnt for sql, cnt in repeats.items() if cnt > 1}

        mode = request.GET.get("mode")
        logger.info(
            "[SQL] path=%s mode=%s queries=%d sql_time_ms=%.2f elapsed_ms=%.2f",
            request.path,
            mode,
            total_queries,
            total_sql_time_ms,
            elapsed,
        )

        if repeated:
            # Log only summary to avoid noisy output
            summary = ", ".join([f"count={cnt}" for cnt in repeated.values()])
            logger.warning(
                "[SQL][N+1] path=%s mode=%s detected repeated queries: %s",
                request.path,
                mode,
                summary,
            )

        return response
