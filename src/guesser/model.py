"""Gap guesser: layered word-sequence models. Words are integers; BREAK cuts a history."""
import collections, itertools
import numpy as np

BREAK, UNK, BACK, D = 0, 1, 3, .8      # BACK: words of history


class KN:
    """Kneser-Ney model over V words with scalar look-ups. `seen(h)`: how much of history h it knows (0 to BACK)."""
    def __init__(self, seqs, V, order=BACK + 1):
        c = [collections.defaultdict(dict) for _ in range(order)]
        for s in seqs:
            h = ()
            for t in s:
                if t == BREAK: h = (); continue
                for k in range(min(len(h), order - 1) + 1):
                    d = c[k][h[len(h) - k:]]; d[t] = d.get(t, 0) + 1
                h = (h + (t,))[-(order - 1):] if order > 1 else ()
        for k in range(1, order - 1):                     # middle orders count different predecessors; the bottom keeps plain counts
            new = collections.defaultdict(dict)
            for h, d in c[k + 1].items():
                for t in d: q = new[h[1:]]; q[t] = q.get(t, 0) + 1
            for h, d in c[k].items():
                if h not in new: new[h] = d
            c[k] = new
        self.V, self.n = V, order; self.c = {h: (d, sum(d.values())) for x in c for h, d in x.items()}

    def p(self, h, t):
        p = 1 / self.V; h = h[-(self.n - 1):] if self.n > 1 else ()
        for k in range(len(h) + 1):
            x = self.c.get(h[len(h) - k:])
            if x is None: break
            p = p * D * len(x[0]) / x[1] + max(x[0].get(t, 0) - D, 0) / x[1]
        return p

    def seen(self, h):
        h = h[-(self.n - 1):] if self.n > 1 else ()
        for k in range(len(h), 0, -1):
            if h[len(h) - k:] in self.c: return k
        return 0

    def tops(self, h, n):
        """Likely next words, from the longest known history down."""
        out = {}
        h = h[-(self.n - 1):] if self.n > 1 else ()
        for k in range(len(h), -1, -1):
            x = self.c.get(h[len(h) - k:])
            if x:
                for t in sorted(x[0], key=x[0].get, reverse=True)[:n]: out.setdefault(t)
            if len(out) >= n: break
        return list(out)[:n]


class Mix:
    """Average of several models. The weights depend on how much of the history the last model knows (0, 1, 2 or more)."""
    def __init__(self, models, weights): self.m, self.w = models, weights; self.memo = {}

    def p(self, h, t):
        r = self.memo.get((h, t))
        if r is None: r = self.memo[h, t] = float(np.dot(self.w[min(self.m[-1].seen(h), 2)], [m.p(h, t) for m in self.m]))
        return r


def em(rows, bucket, n=60):
    """Best averaging weights for rows of model chances, by bucket (0-2)."""
    W = np.full((3, rows.shape[1]), 1 / rows.shape[1])
    for b in range(3):
        x = rows[bucket == b]
        if len(x) < 30: x = rows
        for _ in range(n): r = x * W[b]; W[b] = (r / r.sum(1, keepdims=True)).mean(0)
    return W


def propose(models, left, right, k, rmodels, wide=12, beam=60):
    """Candidate fillings: grown forwards, grown backwards, and joined in the middle. The same list serves every layer set."""
    def grow(ms, h):
        out = {(): 1.0}; h = tuple(h)
        for _ in range(k):
            new = {}
            for f, q in out.items():
                g = (h + f)[-BACK:]
                for t in {t for m in ms for t in m.tops(g, wide)} - {BREAK, UNK}: new[f + (t,)] = q * sum(m.p(g, t) for m in ms) / len(ms)
            out = dict(sorted(new.items(), key=lambda x: -x[1])[:beam])
        return out
    f = grow(models, left); b = {x[::-1]: q for x, q in grow(rmodels, right[::-1]).items()}; c = dict.fromkeys(f) | dict.fromkeys(b)
    if k > 1:
        a = k // 2 + k % 2; heads = list(dict.fromkeys(x[:a] for x in f))[:14]; tails = list(dict.fromkeys(x[a:] for x in b))[:14]; c |= dict.fromkeys(x + y for x, y in itertools.product(heads, tails))
    return list(c)


def chain(m, h, seq):
    """Log chance of seq after history h."""
    s = 0.0; h = tuple(h)[-BACK:]
    for t in seq: s += np.log(m.p(h, t)); h = (h + (t,))[-BACK:]
    return s


def posterior(cands, F, B, left, right, heat):
    """Chance of each candidate, from both directions together, among the candidates."""
    l, r = tuple(left), tuple(right); s = np.array([(chain(F, l, x + r[:BACK]) + chain(B, r[::-1], x[::-1] + l[::-1][:BACK])) / 2 for x in cands]) * heat
    s -= s.max(); s = np.exp(s); return s / s.sum()
