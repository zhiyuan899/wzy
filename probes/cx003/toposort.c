#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

enum { MAX_VERTICES = 256, EXIT_CYCLE = 1, EXIT_INPUT = 2 };

static int read_int(int min, int max, int *out)
{
    char token[64];
    char *end;
    if (scanf("%63s", token) != 1)
        return 0;
    errno = 0;
    long value = strtol(token, &end, 10);
    if (errno || end == token || *end != '\0' || value < min || value > max)
        return 0;
    *out = (int)value;
    return 1;
}

int main(void)
{
    /* Input: vertex count, edge count, then directed edges (from, to). */
    unsigned char edges[MAX_VERTICES][MAX_VERTICES] = {{0}};
    int indegree[MAX_VERTICES] = {0};
    int queue[MAX_VERTICES];
    int vertices, edge_count;
    if (!read_int(0, MAX_VERTICES, &vertices) ||
        !read_int(0, vertices * vertices, &edge_count)) {
        fputs("invalid graph header\n", stderr);
        return EXIT_INPUT;
    }
    for (int i = 0; i < edge_count; ++i) {
        int from, to;
        if (!read_int(0, vertices - 1, &from) || !read_int(0, vertices - 1, &to)) {
            fputs("invalid edge\n", stderr);
            return EXIT_INPUT;
        }
        if (!edges[from][to]) {
            edges[from][to] = 1;
            ++indegree[to];
        }
    }
    char extra;
    if (scanf(" %c", &extra) != EOF || ferror(stdin)) {
        fputs("invalid trailing input\n", stderr);
        return EXIT_INPUT;
    }

    /* Kahn's algorithm, with a FIFO queue for vertices of indegree zero. */
    int head = 0, tail = 0;
    for (int vertex = 0; vertex < vertices; ++vertex)
        if (indegree[vertex] == 0)
            queue[tail++] = vertex;
    while (head < tail) {
        int from = queue[head++];
        for (int to = 0; to < vertices; ++to)
            if (edges[from][to] && --indegree[to] == 0)
                queue[tail++] = to;
    }
    if (tail != vertices) {
        fputs("cycle detected\n", stderr);
        return EXIT_CYCLE;
    }
    for (int i = 0; i < vertices; ++i)
        printf("%s%d", i ? " " : "", queue[i]);
    putchar('\n');
    return 0;
}
