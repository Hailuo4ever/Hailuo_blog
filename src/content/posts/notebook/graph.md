---
title: 图论 (Notebook)
published: 2026-12-19
description: "Graph Theory"
image: https://img.hailuo4ever.com/cover/notebook.png
tags: [算法笔记, Notebook]
category: "Algo_Notes"
draft: false
lang: ""
---

# 分层图最短路

分层图是一种建模技巧，它的核心思想是：**当到达同一个节点时，仅记录“当前位置”不够，还需要记录某种额外状态，就把一个节点拆成多个状态节点。（特殊操作会改变未来的决策能力，因此需要增加一维状态）**，然后再在扩展后的图上运行 Dijkstra、BFS 或 0-1 BFS。

## 例题：洛谷 P4568

### 思路

假设原图中存在一条边 $u \to v$，边权为 $w$，对于每一层 $j$，我们都有两种选择。

1. 正常支付费用：不使用特殊操作，停留在第 $j$ 层。$(u, j) \to (v, j)$，边权为 $w$。
2. 让当前边免费：使用一次特殊操作，从第 $j$ 层进入第 $j+1$ 层，边权为 $0$，前提是 $j < k$

状态转移：定义 $dist[u][j]$ 表示从起点 $s$ 出发，到达节点 $u$，并且恰好使用了 $j$ 次免费机会时的最短距离。

对于边 $u \to v$，边权为 $w$，转移为：

不使用免费机会：$dist[v][j]=\min \left(dist[v][j],dist[u][j]+w\right)$；

使用一次免费机会：当 $j < k$ 时：$dist[v][j+1]=\min \left(dist[v][j+1],dist[u][j]\right)$。

### Code

```c++
// Problem: Luogu P4568
// Contest: Luogu
// URL: https://www.luogu.com.cn/problem/P4568
// Time: 2026-06-07 10:43:47
#include <bits/stdc++.h>
using namespace std;

// clang-format off
#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define fastio() ios::sync_with_stdio(0); cin.tie(0); cout.tie(0);
// clang-format on

using ll = long long;
using ull = unsigned long long;
using pii = pair<int, int>;
using pdd = pair<double, double>;
using pll = pair<long long, long long>;
using i128 = __int128;

const int dx[] = {-1, 0, 1, 0, -1, 1, 1, -1};
const int dy[] = {0, 1, 0, -1, 1, 1, -1, -1};
const int inf = 0x3f3f3f3f;
const int N = 0;

struct Edge
{
    int v, w;
};

void solve()
{
    int n, m, k;
    cin >> n >> m >> k;

    int s, t;
    cin >> s >> t;
    s++, t++;

    vector<vector<Edge>> g(n + 1);
    for (int i = 1; i <= m; i++)
    {
        int u, v, w;
        cin >> u >> v >> w;
        u++, v++;

        g[u].push_back({v, w});
        g[v].push_back({u, w});
    }

    vector<vector<int>> dist(n + 1, vector<int>(k + 1, inf));

    using state = array<int, 3>;
    priority_queue<state, vector<state>, greater<state>> pq;
    dist[s][0] = 0;
    pq.push({0, s, 0});

    while (!pq.empty())
    {
        auto [d, u, s] = pq.top();
        pq.pop();

        if (d > dist[u][s])
            continue;

        for (auto [v, w]: g[u])
        {
            if (dist[v][s] > d + w)
            {
                dist[v][s] = d + w;
                pq.push({dist[v][s], v, s});
            }

            if (s < k && dist[v][s + 1] > d)
            {
                dist[v][s + 1] = d;
                pq.push({dist[v][s + 1], v, s + 1});
            }
        }
    }

    int res = inf;
    for (int i = 0; i <= k; i++)
        res = min(res, dist[t][i]);
    cout << res << endl;
}

int main()
{
    fastio();

    int T = 1;
    // cin >> T;

    while (T--)
        solve();

    return 0;
}

```

# LCA

## 思路

假设我们想求 $LCA$，朴素的办法是让两个节点不断向父亲走，但这样太慢了，于是我们考虑**倍增**。

定义 $fa[u][j]$ 表示 $u$ 的 $2^j$ 级祖先。整个 $fa$ 数组可以通过一次 $dfs$ 预处理求出。

```c++
fa[u][0] = p;

for (int j = 1; j < lg; j++)
    fa[u][j] = fa[fa[u][j - 1]][j - 1];
```

如果我们要从 $u$ 向上跳 $2^j$ 层，可以分两次，先跳 $2^{j-1}$ 层到达 $fa[u][j-1]$，然后再从这里跳 $2^{j-1}$ 层，所以 $fa[fa[u][j-1]][j-1]$ 即为 $u$ 的 $2^j$ 级祖先。

同时还需要记录每个点的深度。

在查询时，需要先保证 $u$ 的深度一定不比 $v$ 浅。我们先把两个节点尽量跳到同一个深度，但保证 $u$ 不在 $v$ 上方。

两个节点同深度后，如果 $u=v$，那么 $lca(u,v)=v$。否则我们让两个节点一起向上跳，但我们不能直接跳到公共祖先，而是保持他们在公共祖先的下方。因为如果再跳，有可能刚好跳到一个祖先，也有可能直接超过去了。最后应该跳到如下的形式，返回 $fa[u][0]$ 即可。

```c++
        LCA
       /   \
      u     v
```

## Code

```c++
struct LCA
{
    int n, lg;
    vector<vector<int>> g, fa;
    vector<int> dep;

    LCA(int n) : n(n)
    {
        lg = 1;
        while ((1 << lg) <= n)
            lg++;

        g.resize(n + 1);
        dep.resize(n + 1);
        fa.assign(n + 1, vector<int>(lg));
    }

    void add(int u, int v)
    {
        g[u].eb(v);
        g[v].eb(u);
    }

    void dfs(int u, int p)
    {
        dep[u] = dep[p] + 1;
        fa[u][0] = p;

        for (int j = 1; j < lg; j++)
            fa[u][j] = fa[fa[u][j - 1]][j - 1];

        for (int v: g[u])
        {
            if (v == p)
                continue;
            dfs(v, u);
        }
    }

    void build(int rt = 1)
    {
        dfs(rt, 0);
    }

    int lca(int u, int v)
    {
        if (dep[u] < dep[v])
            swap(u, v);

        for (int j = lg - 1; j >= 0; j--)
        {
            if (dep[fa[u][j]] >= dep[v])
                u = fa[u][j];
        }

        if (u == v)
            return u;

        for (int j = lg - 1; j >= 0; j--)
        {
            if (fa[u][j] != fa[v][j])
            {
                u = fa[u][j];
                v = fa[v][j];
            }
        }

        return fa[u][0];
    }
};
// LCA tr(n), tr.add(u, v), tr.build(root), tr.lca(u, v)

```



# 强联通分量（SCC）

在有向图中，如果两个点 $u,v$ 满足 $u\to v$ 且 $v\to u$，那么他们是互相可达的。

如果一个点集中的任意两个点都互相可达，那么这个点集就是一个强联通分量，简称 $SCC$。

强联通分量具有重要的意义，由于内部所有点互相可达，因此这些点本质上可以缩成一个点。而**一个重要的性质是，把一张有向图的所有 $SCC$ 缩点后，得到的图一定是一张有向无环图**。缩点后可以进行 $DP$ 或拓扑序。

> [!NOTE]
>
> 强联通分量一般用有向图 `tarjan` 求解。

## Tarjan 缩点

$Tarjan$ 的基本原理是进行一次 $DFS$，把图组织成一棵搜索树。在这个过程中维护两个数组：`dfn[u]` 和 `low[u]`。

`dfn[u]` 表示点 $u$ 第一次被 $DFS$ 访问的时间，`low[u]` 表示从 $u$ 出发，在当前 $DFS$ 结构中能够到达的最早祖先时间戳。

**这样维护是因为，祖先到后代的可达性已经由 $dfs$ 确定，我们需要知道后代能不能回到祖先，因此记录 $low$**。 

还需要在搜索过程中维护一个栈，表示**哪些点所属的强连通分量还没有被确定**。因为每个节点可能有两种情况：被搜到了但没有确定它属于哪个强连通分量，或者已经确定了所处的强联通分量。栈的第二个作用是找到一个强连通分量后，把他们整体取出来。

> ```c++
> 1 → 2 → 3
> ↑       ↓
> └───────┘
> ```
>
> 显然 `dfn[1] = 1`，`dfn[2] = 2`，`dfn[3] = 3`。但从 $3$ 可以沿边 $3 \to 1$ 回到一个更早访问的点 $1$。所以 `low[3] = 1`，而又因为 $2 \to 3 \to 1$，所以 `low[2] = 1`，同理 `low[1] = 1`。

考虑在 $DFS$ 过程中，会遇到哪几种边。假设现在枚举到了边 $u \to v$。，$Tarjan$ 主要分三种情况。

1. $v$ 之前没有被访问过：我们继续搜索 $v$，等 $v$ 搜完了以后更新 `low[u] = min(low[u], low[v])`。因为如果 $v$ 能回到一个更早的祖先，显然 $u$ 也可以。
2. $v$ 已经被访问过，并且仍然在栈中：`low[u] = min(low[u], dfn[v])`，这个边通常可以理解成：当前搜索路径重新连回了一个仍然活跃的老点。注意这里在栈中是很重要的，因为如果出栈，说明他属于另一个已经被确定下来的连通分量，而不是当前的。如果 `dfn[u] == low[u]`，说明 $u$ 是一个 $SCC$ 的 $DFS$ 根，此时从栈顶不断弹点，直到弹出 $u$。
3. $v$ 已经被访问过，并且不在栈中：说明 $v$ 已搜索完毕，其所在的连通分量也已经被处理，因此不需要操作。

> 为什么 `dfn[u] == low[u]` 就能形成强连通分量？
>
> ```c++
> 1 → 2 → 3  dfn: 1, 2, 3
> ↑       ↓
> └───────┘  low: 1, 1, 1
> ```
>
> 对于 $3$，`low[3] != dfn[3]`，说明 $3$ 可以回到更早的点，因此 $3$ 不是这个 $SCC$ 的根。对于 $2$ 同理。
>
> 直到 $1$，有 `low[1] == dfn[1]`，说明这个强联通结构最多只能回到 $1$，无法再回到 $1$ 前面的活跃祖先。
>
> 所以 $1$ 就是这个强连通分量的最上层节点。当前栈中从栈顶到 $1$ 全部属于同一个强连通分量。

## 缩点后处理

### 有向无环图

对于 $SCC$ 模板。执行 `auto bel = scc.work()` 后，`bel[u]` 表示 $u$ 所属 $SCC$ 分量的编号。然后建立一张新的有向图，描述各个分量之间的连通关系。

```c++
int C = scc.cnt;
vector<vector<int>> g(C);

for (int u = 1; u <= n; u++)
{
    for (int v : scc.adj[u])
    {
        int x = bel[u], y = bel[v];

        if (x != y)
            g[x].push_back(y);
    }
}
```

### 点权

假如每个点有点权 $a[i]$，我们可以合并每个强联通分量的点权。

```c++
vector<long long> val(scc.cnt);

for (int i = 1; i <= n; i++)
    val[bel[i]] += a[i];
```

## 应用

### 有向图上的最长路 / 最大收益

[P3387 【模板】缩点 / 强连通分量 - 洛谷](https://www.luogu.com.cn/problem/P3387)

缩点后得到有向无环图，和所有强联通分量的点权。我们考虑在这张有向无环图上 $DP$。

定义 $dp[v]$ 为走到编号为 $v$ 的强连通分量时的最大收益。对于 $u\to v$，显然转移方程为 $dp_v=\max(dp_v,dp_u+val_v)$。

使用拓扑排序来 $DP$ 即可。

### 最少从几个点出发才能遍历整张图

考虑缩点之后变成的有向无环图。在这张图中，如果一个强联通分量的入度为 $0$，说明没有其它的强连通分量可以到达它，因此必须从它的内部选一个起点，因此答案为缩点图中入度为 $0$ 的 $SCC$ 数量。

### 最少加多少条边使整个图强联通

设入度为 $0$ 的 $SCC$ 数量为 $S$，设出度为 $0$ 的 $SCC$ 数量为 $T$。

如果只有一个强联通分量，答案为 $0$，否则答案为 $max(S,T)$。

## Code

```c++
struct SCC
{
    int n;
    vector<vector<int>> adj;
    vector<int> stk;
    vector<int> dfn, low, bel;
    int cur, cnt;

    SCC() {}
    SCC(int n)
    {
        init(n);
    }

    void init(int n)
    {
        this->n = n;
        adj.assign(n + 1, {});
        dfn.assign(n + 1, -1);
        low.resize(n + 1);
        bel.assign(n + 1, -1);
        stk.clear();
        cur = cnt = 0;
    }

    void addEdge(int u, int v)
    {
        adj[u].push_back(v);
    }

    void dfs(int x)
    {
        dfn[x] = low[x] = cur++;
        stk.push_back(x);

        for (auto y: adj[x])
        {
            if (dfn[y] == -1)
            {
                dfs(y);
                low[x] = min(low[x], low[y]);
            }
            else if (bel[y] == -1)
                low[x] = min(low[x], dfn[y]);
        }

        if (dfn[x] == low[x])
        {
            int y;
            do
            {
                y = stk.back();
                bel[y] = cnt;
                stk.pop_back();
            } while (y != x);
            cnt++;
        }
    }

    vector<int> work()
    {
        for (int i = 1; i <= n; i++)
            if (dfn[i] == -1)
                dfs(i);

        return bel;
    }
};

// 1-indexed
// SCC scc(n);
// scc.addEdge(u, v);
// auto bel = scc.work();
// int cnt = scc.cnt;


// -------------------------------------------------------------

vector<int> stk;
vector<int> dfn(n + 1, -1), low(n + 1), bel(n + 1, -1);
int cur = 0, cnt = 0;

auto tarjan = [&](auto &&self, int x) -> void
{
    dfn[x] = low[x] = cur++;
    stk.push_back(x);

    for (auto y: g[x])
    {
        if (dfn[y] == -1)
        {
            self(self, y);
            low[x] = min(low[x], low[y]);
        }
        else if (bel[y] == -1)
            low[x] = min(low[x], dfn[y]);
    }

    if (dfn[x] == low[x])
    {
        int y;
        do
        {
            y = stk.back();
            stk.pop_back();
            bel[y] = cnt;
        } while (y != x);

        cnt++;
    }
};

for (int i = 1; i <= n; i++)
    if (dfn[i] == -1)
        tarjan(tarjan, i);

```

# 2 - SAT

有 $n$ 个布尔变量 $x_1\sim x_n$，另有 $m$ 个需要满足的条件，每个条件的形式都是 「$x_i$ 为 `true` / `false` 或 $x_j$ 为 `true` / `false`」。比如 「$x_1$ 为真或 $x_3$ 为假」、「$x_7$ 为假或 $x_2$ 为假」。

2-SAT 问题的目标是给每个变量赋值使得所有条件得到满足。其中的 $2$ 实际上指的是每个约束最多包含两个文字。

## 思路

首先我们将条件的约束转化成蕴含关系式 $(A_1\lor B_1)\land(A_2\lor B_2)\land\cdots\land(A_m\lor B_m)$。

**我们可以将已知条件建模成一张蕴含图**。考虑 $A\lor B$ 只有在 $A=0$ 且 $B=0$ 时取到假，**因此存在等价关系 ${A\lor B\iff(\neg A\Rightarrow B)\land(\neg B\Rightarrow A)}$**。显然一个变量需要两个点，我们在这个 $2n$ 节点的图上直接建边。边 $A\rightarrow B$ 表示如果选择 $A$，就一定要选择 $B$。

> 这里的思路是：首先把非法情况写出来，然后取反这个非法情况，得到一个含有 $OR$ 的表达式，然后建图。

考虑到这张蕴含图，由上所述，边 $A\rightarrow B$ 表示如果选择 $A$，就一定要选择 $B$。这启发我们对这张图缩点并跑强联通分量，不难发现 $x_i,\neg x_i$ 不能互相推出，否则必然存在逻辑矛盾。

因此，**`2-SAT` 有解的充要条件是：$\forall i,\; SCC(x_i)\neq SCC(\neg x_i)$**。

考虑如何构造解集，我们根据缩点后的有向无环图的拓扑顺序来选。如果某个状态推出另一个状态，那么我们不能把前者设为“选中”，同时把后者设为“不选”。由于求强联通分量时，编号是按照弹栈顺序的，也就是缩点有向无环图的逆拓扑序，因此按照这个顺序构造即可。

## 常用建模

| 题意               | 逻辑式                             | 写法                                            |
| ------------------ | ---------------------------------- | ----------------------------------------------- |
| $x,y$ 至少一个为真 | $x\lor y$                          | `addClause(x,1,y,1)`                            |
| $x,y$ 不能同时真   | $\neg x\lor\neg y$                 | `addClause(x,0,y,0)`                            |
| $x,y$ 至多一个真   | 同上                               | `addClause(x,0,y,0)`                            |
| $x,y$ 恰好一个真   | $(x\lor y)\land(\neg x\lor\neg y)$ | 两个 clause                                     |
| $x,y$ 相同         | $x\leftrightarrow y$               | `addClause(x, 0, y, 1); addClause(x, 1, y, 0);` |
| $x,y$ 不同         | $x\oplus y$                        | `addClause(x, 1, y, 1); addClause(x, 0, y, 0);` |
| $x\Rightarrow y$   | $\neg x\lor y$                     | `addClause(x,0,y,1)`                            |
| 强制 $x=1$         | $x\lor x$                          | `addClause(x,1,x,1)`                            |
| 强制 $x=0$         | $\neg x\lor\neg x$                 | `addClause(x,0,x,0)`                            |

## 模板代码

```c++
struct TwoSat
{
    int n;
    vector<vector<int>> e;
    vector<bool> ans;
    TwoSat(int n) : n(n), e(2 * n + 1), ans(n + 1) {}

    void addClause(int u, bool f, int v, bool g)
    {
        e[2 * u - 1 + !f].push_back(2 * v - 1 + g);
        e[2 * v - 1 + !g].push_back(2 * u - 1 + f);
    }

    bool satisfiable()
    {
        vector<int> id(2 * n + 1, -1), dfn(2 * n + 1, -1), low(2 * n + 1, -1);
        vector<int> stk;
        int now = 0, cnt = 0;

        auto tarjan = [&](auto &&self, int u) -> void
        {
            stk.push_back(u);
            dfn[u] = low[u] = now++;

            for (auto v: e[u])
            {
                if (dfn[v] == -1)
                {
                    self(self, v);
                    low[u] = min(low[u], low[v]);
                }
                else if (id[v] == -1)
                    low[u] = min(low[u], dfn[v]);
            }

            if (dfn[u] == low[u])
            {
                int v;
                do
                {
                    v = stk.back();
                    stk.pop_back();
                    id[v] = cnt;
                } while (v != u);
                ++cnt;
            }
        };

        for (int i = 1; i <= 2 * n; i++)
            if (dfn[i] == -1)
                tarjan(tarjan, i);

        for (int i = 1; i <= n; i++)
        {
            if (id[2 * i - 1] == id[2 * i])
                return false;

            ans[i] = id[2 * i - 1] > id[2 * i];
        }

        return true;
    }
};

```

# 欧拉路径 / 欧拉回路

给定一张图，如果存在一条路径，使得图中的每一条边都恰好经过一次，那么这条路径就叫欧拉路径。

| 问题       | 要求                         |
| ---------- | ---------------------------- |
| 欧拉路径   | 每条**边**恰好一次           |
| 欧拉回路   | 每条**边**恰好一次且回到起点 |
| 哈密顿路径 | 每个**点**恰好一次           |
| 哈密顿回路 | 每个**点**恰好一次且回到起点 |

## 判定定理

### 无向图

如果存在欧拉回路，显然当我们经过任意一个点时，只要进入了这个点，就必须通过另外一条边离开这个点。**因此边一定是成对出现的**。

所以普通点的度数一定是偶数。且由于能从起点回到原点，因此起终点也不存在只进不出或者只出不进的情况。

因此，**无向图存在欧拉回路，当且仅当所有有边的点连通，并且所有点度数均为偶数**。

我们考虑欧拉路径。欧拉路径和欧拉回路的区别在于允许起点和终点不相同。考虑起点和终点的度数，一个只出一次，一个只进一次，显然是奇度的。因此，**无向图存在欧拉路径，当且仅当所有有边的点连通，并且奇度顶点数量为 $0$ 或 $2$**。

### 有向图

有向图需要分别考虑入度和出度。考虑欧拉回路，如果要回到起点，每个点都必须满足入度和出度相同。因此，**有向图存在欧拉回路，当且仅当所有有边的点连通，并且对所有点，有 $in[u]=out[u]$**。

考虑有向图的欧拉路径，起点比普通点多出去一次，有 $out[S]=in[S]+1$；终点比普通点多进来一次，有 $in[T]=out[T]+1$。其余点均有 $in[u]=out[u]$。因此，**有向图存在非闭合欧拉路径时，恰好有一个起点的 `out - in = 1`，恰好有一个终点的 `in = out - 1`，其余点 `in = out`**。

## Hierholzer 算法

Hierholzer 的本质是特殊一些的 DFS，核心是**确定一条边在最终欧拉路中的位置**。

在 DFS 过程中，如果简单地看到没走过的边就走，容易直接进循环，但并没有验证完其他的边。因此我们需要**一直走没走过的边，直到无路可走时，再把当前点加入答案**。大致思路如下：

```c++
dfs(u)
{
    while (u 还有没有走过的边)
    {
        取一条 u -> v
        删除这条边
        dfs(v)
    }

    ans.push_back(u);
}
```

> [!NOTE]
>
> 1. 由于 DFS 的递归是从深到浅 `return` 的，所以最终答案需要反转。
>
> 2. 对于无向图，我们需要给两条边赋予相同编号，防止重复走。
> 3. 如果每次 DFS 都从头扫一遍每个点的邻接情况，可能会导致复杂度变差，因此记录 `cur[u]` 表示 $u$ 的邻接表已经扫描到哪里。

[记录详情 - 洛谷 | P7771 有向图欧拉路径](https://www.luogu.com.cn/record/296325313)

[记录详情 - 洛谷 | P2731 无向图欧拉路径](https://www.luogu.com.cn/record/296322944)

## 模板代码

```c++
struct Euler
{
    int n, m = 0, type = 0;
    bool dir; // true 有向图，false 无向图
    vector<vector<pii>> adj;
    vector<int> deg;

    Euler(int n, bool dir) : n(n), dir(dir), adj(n + 1), deg(n + 1) {}

    void addEdge(int u, int v)
    {
        adj[u].eb(v, ++m);

        if (dir)
            deg[u]++, deg[v]--;
        else
            adj[v].eb(u, m), deg[u]++, deg[v]++;
    }

    int getStart()
    {
        if (!m)
            return type = 2, 1;

        if (dir)
        {
            int s = -1, cntS = 0, cntT = 0;

            for (int u = 1; u <= n; u++)
            {
                if (deg[u] == 1)
                    cntS++, s = u;
                else if (deg[u] == -1)
                    cntT++;
                else if (deg[u] != 0)
                    return -1;
            }

            if (cntS == 1 && cntT == 1)
                return type = 1, s;

            if (cntS || cntT)
                return -1;
        }
        else
        {
            int s = -1, cnt = 0;

            for (int u = 1; u <= n; u++)
                if (deg[u] & 1)
                {
                    cnt++;
                    if (s == -1)
                        s = u;
                }

            if (cnt == 2)
                return type = 1, s;

            if (cnt)
                return -1;
        }

        type = 2;
        for (int u = 1; u <= n; u++)
            if (!adj[u].empty())
                return u;

        return -1;
    }

    vector<int> work()
    {
        type = 0;
        int s = getStart();

        if (s == -1)
            return {};

        for (int u = 1; u <= n; u++)
            sort(all(adj[u]));

        vector<int> cur(n + 1), ans;
        vector<char> vis(m + 1);

        auto dfs = [&](auto &&self, int u) -> void
        {
            while (cur[u] < adj[u].size())
            {
                auto [v, id] = adj[u][cur[u]++];

                if (vis[id])
                    continue;

                vis[id] = true;
                self(self, v);
            }

            ans.eb(u);
        };

        dfs(dfs, s);

        if (ans.size() != m + 1)
            return type = 0, vector<int>{};

        reverse(all(ans));
        return ans;
    }
};

```

```c++
Euler e(n, false); // 无向图
Euler e(n, true); // 有向图

for (int i = 1; i <= m; i++)
{
    int u, v;
    cin >> u >> v;
    e.addEdge(u, v);
}

auto ans = e.work();
```

# 树链剖分（HLD）

树链剖分用于将树上路径问题转化为若干个数组区间问题。它给整棵树的所有节点赋一个 $dfn$ 编号，满足以下性质：一条重链上的节点编号连续、一个节点的整棵子树编号连续、任意的 $u\to v$ 路径都可以拆成 $O(\log n)$ 条重链。套上线段树即可进行很多操作。

## 原理

树链剖分通常需要维护如下的信息：

| 数组     | 含义                   |
| -------- | ---------------------- |
| `fa[u]`  | $u$ 的父亲             |
| `dep[u]` | $u$ 的深度             |
| `siz[u]` | $u$ 的子树大小         |
| `son[u]` | $u$ 的重儿子           |
| `top[u]` | $u$ 所在重链的链顶     |
| `dfn[u]` | $u$ 在线性序列中的编号 |

第一次 $dfs$ 我们需要处理出所有的重儿子信息。$u$ 的重儿子定义为 $u$ 的所有儿子中 $siz$ 最大的。

第二次 $dfs$ 我们剖出重链。定义 `dfs2(u, tp)`，其中 $tp$ 表示 $u$ 所在重链的链顶。由于我们希望剖出重链，所以先 $dfs$ 重儿子，再 $dfs$ 其他儿子。

考虑如何处理路径问题。对于路径 $u\rightarrow v$，如果 `top[u] = top[v]`，那么他们在一条重链，也就是一个连续的区间上，不需要特殊处理。考虑 `top[u] != top[v]` 的情况。

> 例如，路径可能是 `5 -> 2 -> 1 -> 3 -> 7`，但树剖希望拆成 `5, 1 -> 2, 3 -> 7`，每一段都是一条重链内部的连续区间，而我们的目的是不断把路径两端所在的重链剥掉。
>

首先我们要把不同链的两个点跳到同一条上。我们每次处理完整的 $top[u]\to u$ 区间，不断向 $top[u]$ 跳。

```c++
while (top[u] != top[v]) // 只要不在同一条链，就继续拆
{
    if (dep[top[u]] < dep[top[v]]) // 保证 top[u] 是两个链顶里更深的那个
        swap(u, v);

    query(dfn[top[u]], dfn[u]); // 把当前确定属于路径的 top[u] -> u 整条重链处理掉

    u = fa[top[u]]; // 跨过轻边向 LCA 靠近
}
```

跨过轻边以后，处理最后一段区间，按照正常 $dfn$ 处理即可。

## Code

### 模板

```c++
struct HLD
{
    int n, cur;

    vector<vector<int>> g;
    vector<int> fa, dep, siz, son, top, dfn;

    HLD() {}

    HLD(int n)
    {
        init(n);
    }

    void init(int n)
    {
        this->n = n;
        cur = 0;

        g.assign(n + 1, {});
        fa.assign(n + 1, 0);
        dep.assign(n + 1, 0);
        siz.assign(n + 1, 0);
        son.assign(n + 1, 0);
        top.assign(n + 1, 0);
        dfn.assign(n + 1, 0);
    }

    void addEdge(int u, int v)
    {
        g[u].push_back(v);
        g[v].push_back(u);
    }

    void dfs1(int u, int p)
    {
        fa[u] = p;
        dep[u] = dep[p] + 1;
        siz[u] = 1;

        for (auto v: g[u])
        {
            if (v == p)
                continue;

            dfs1(v, u);

            siz[u] += siz[v];

            if (!son[u] || siz[v] > siz[son[u]])
                son[u] = v;
        }
    }

    void dfs2(int u, int tp)
    {
        top[u] = tp;
        dfn[u] = ++cur;

        if (son[u])
            dfs2(son[u], tp);

        for (auto v: g[u])
        {
            if (v == fa[u] || v == son[u])
                continue;

            dfs2(v, v);
        }
    }

    void work(int root = 1)
    {
        dfs1(root, 0);
        dfs2(root, root);
    }

    int lca(int u, int v)
    {
        while (top[u] != top[v])
        {
            if (dep[top[u]] < dep[top[v]])
                swap(u, v);

            u = fa[top[u]];
        }

        return dep[u] < dep[v] ? u : v;
    }

    bool isAncestor(int u, int v)
    {
        return dfn[u] <= dfn[v] && dfn[v] <= dfn[u] + siz[u] - 1;
    }
};
```

### 模板（洛谷 P3384）

[R299689230 - 记录详情 - 洛谷](https://www.luogu.com.cn/record/299689230)

```c++
// Problem: Luogu P3384
// Contest: Luogu
// URL: https://www.luogu.com.cn/problem/P3384
// Time: 2026-09-25 21:51:31
#include <bits/stdc++.h>
using namespace std;

// clang-format off
#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define fastio() ios::sync_with_stdio(0); cin.tie(0); cout.tie(0);
#define eb emplace_back
// clang-format on

using ll = long long;
using ld = long double;
using ull = unsigned long long;
using pii = pair<int, int>;
using pdd = pair<double, double>;
using pll = pair<long long, long long>;
using i128 = __int128;

const int dx[] = {-1, 0, 1, 0, -1, 1, 1, -1};
const int dy[] = {0, 1, 0, -1, 1, 1, -1, -1};
const int inf = 0x3f3f3f3f;
const int N = 0;
const ll INF = 4e18;
ll mod;

mt19937 rnd(chrono::steady_clock::now().time_since_epoch().count());
int rand(int l, int r)
{
    return uniform_int_distribution{l, r}(rnd);
}

struct HLD
{
    int n, cur;

    vector<vector<int>> g;
    vector<int> fa, dep, siz, son, top, dfn;

    HLD() {}

    HLD(int n)
    {
        init(n);
    }

    void init(int n)
    {
        this->n = n;
        cur = 0;

        g.assign(n + 1, {});
        fa.assign(n + 1, 0);
        dep.assign(n + 1, 0);
        siz.assign(n + 1, 0);
        son.assign(n + 1, 0);
        top.assign(n + 1, 0);
        dfn.assign(n + 1, 0);
    }

    void addEdge(int u, int v)
    {
        g[u].push_back(v);
        g[v].push_back(u);
    }

    void dfs1(int u, int p)
    {
        fa[u] = p;
        dep[u] = dep[p] + 1;
        siz[u] = 1;

        for (auto v: g[u])
        {
            if (v == p)
                continue;

            dfs1(v, u);

            siz[u] += siz[v];

            if (!son[u] || siz[v] > siz[son[u]])
                son[u] = v;
        }
    }

    void dfs2(int u, int tp)
    {
        top[u] = tp;
        dfn[u] = ++cur;

        if (son[u])
            dfs2(son[u], tp);

        for (auto v: g[u])
        {
            if (v == fa[u] || v == son[u])
                continue;

            dfs2(v, v);
        }
    }

    void work(int root = 1)
    {
        dfs1(root, 0);
        dfs2(root, root);
    }

    int lca(int u, int v)
    {
        while (top[u] != top[v])
        {
            if (dep[top[u]] < dep[top[v]])
                swap(u, v);

            u = fa[top[u]];
        }

        return dep[u] < dep[v] ? u : v;
    }

    bool isAncestor(int u, int v)
    {
        return dfn[u] <= dfn[v] && dfn[v] <= dfn[u] + siz[u] - 1;
    }
};

template<class Info, class Tag>
struct LazySegmentTree
{
    int n;
    vector<Info> info;
    vector<Tag> tag;

    LazySegmentTree() : n(0) {}

    LazySegmentTree(int n_, Info v = Info())
    {
        init(n_, v);
    }

    template<class T>
    LazySegmentTree(const vector<T> &a)
    {
        init(a);
    }

    void init(int n_, Info v = Info())
    {
        vector<Info> a(n_ + 1, v);
        init(a);
    }

    template<class T>
    void init(const vector<T> &a)
    {
        n = (int) a.size() - 1;

        info.assign(n * 4 + 5, Info());
        tag.assign(n * 4 + 5, Tag());

        if (n)
            build(1, 1, n, a);
    }

    template<class T>
    void build(int i, int l, int r, const vector<T> &a)
    {
        if (l == r)
        {
            info[i] = a[l];
            return;
        }

        int mid = (l + r) >> 1;

        build(i << 1, l, mid, a);
        build(i << 1 | 1, mid + 1, r, a);

        pull(i);
    }

    void pull(int i)
    {
        info[i] = info[i << 1] + info[i << 1 | 1];
    }

    void apply(int i, const Tag &v)
    {
        info[i].apply(v);
        tag[i].apply(v);
    }

    void push(int i)
    {
        apply(i << 1, tag[i]);
        apply(i << 1 | 1, tag[i]);

        tag[i] = Tag();
    }

    void modify(int pos, const Info &v)
    {
        modify(1, 1, n, pos, v);
    }

    void modify(int i, int l, int r, int pos, const Info &v)
    {
        if (l == r)
        {
            info[i] = v;
            tag[i] = Tag();
            return;
        }

        push(i);

        int mid = (l + r) >> 1;

        if (pos <= mid)
            modify(i << 1, l, mid, pos, v);
        else
            modify(i << 1 | 1, mid + 1, r, pos, v);

        pull(i);
    }

    void rangeApply(int l, int r, const Tag &v)
    {
        rangeApply(1, 1, n, l, r, v);
    }

    void rangeApply(int i, int l, int r, int ql, int qr, const Tag &v)
    {
        if (ql <= l && r <= qr)
        {
            apply(i, v);
            return;
        }

        push(i);

        int mid = (l + r) >> 1;

        if (ql <= mid)
            rangeApply(i << 1, l, mid, ql, qr, v);

        if (qr > mid)
            rangeApply(i << 1 | 1, mid + 1, r, ql, qr, v);

        pull(i);
    }

    Info query(int l, int r)
    {
        return query(1, 1, n, l, r);
    }

    Info query(int i, int l, int r, int ql, int qr)
    {
        if (ql <= l && r <= qr)
            return info[i];

        push(i);

        int mid = (l + r) >> 1;

        if (qr <= mid)
            return query(i << 1, l, mid, ql, qr);

        if (ql > mid)
            return query(i << 1 | 1, mid + 1, r, ql, qr);

        return query(i << 1, l, mid, ql, qr) + query(i << 1 | 1, mid + 1, r, ql, qr);
    }

    template<class F>
    int findFirst(int l, int r, F &&pred)
    {
        return findFirst(1, 1, n, l, r, pred);
    }

    template<class F>
    int findFirst(int i, int l, int r, int ql, int qr, F &pred)
    {
        if (r < ql || qr < l)
            return -1;

        if (ql <= l && r <= qr && !pred(info[i]))
            return -1;

        if (l == r)
            return l;

        push(i);

        int mid = (l + r) >> 1;

        int res = findFirst(i << 1, l, mid, ql, qr, pred);

        if (res == -1)
            res = findFirst(i << 1 | 1, mid + 1, r, ql, qr, pred);

        return res;
    }

    template<class F>
    int findLast(int l, int r, F &&pred)
    {
        return findLast(1, 1, n, l, r, pred);
    }

    template<class F>
    int findLast(int i, int l, int r, int ql, int qr, F &pred)
    {
        if (r < ql || qr < l)
            return -1;

        if (ql <= l && r <= qr && !pred(info[i]))
            return -1;

        if (l == r)
            return l;

        push(i);

        int mid = (l + r) >> 1;

        int res = findLast(i << 1 | 1, mid + 1, r, ql, qr, pred);

        if (res == -1)
            res = findLast(i << 1, l, mid, ql, qr, pred);

        return res;
    }
};

struct Tag
{
    ll add = 0;
    void apply(const Tag &v)
    {
        add = (add + v.add) % mod;
    }
};

struct Info
{
    ll sum = 0, len = 1;
    void apply(const Tag &v)
    {
        sum = (sum + v.add * len) % mod;
    }
};

Info operator+(const Info &a, const Info &b)
{
    Info c;
    c.sum = (a.sum + b.sum) % mod;
    c.len = a.len + b.len;
    return c;
}

void solve()
{
    int n, m, r;
    cin >> n >> m >> r >> mod;

    vector<ll> a(n + 1);
    for (int i = 1; i <= n; i++)
        cin >> a[i];

    HLD hld(n);
    for (int i = 1, u, v; i <= n - 1; i++)
        cin >> u >> v, hld.addEdge(u, v);

    hld.work(r);

    vector<Info> b(n + 1);
    for (int i = 1; i <= n; i++)
        b[hld.dfn[i]].sum = a[i] % mod;

    LazySegmentTree<Info, Tag> seg(b);

    auto pathAdd = [&](int x, int y, ll z) -> void
    {
        z %= mod;

        while (hld.top[x] != hld.top[y])
        {
            if (hld.dep[hld.top[x]] < hld.dep[hld.top[y]])
                swap(x, y);

            seg.rangeApply(hld.dfn[hld.top[x]], hld.dfn[x], Tag{z});
            x = hld.fa[hld.top[x]];
        }

        if (hld.dep[x] > hld.dep[y])
            swap(x, y);

        seg.rangeApply(hld.dfn[x], hld.dfn[y], Tag{z});
    };

    auto pathQuery = [&](int x, int y) -> ll
    {
        ll res = 0;

        while (hld.top[x] != hld.top[y])
        {
            if (hld.dep[hld.top[x]] < hld.dep[hld.top[y]])
                swap(x, y);

            res = (res + seg.query(hld.dfn[hld.top[x]], hld.dfn[x]).sum) % mod;

            x = hld.fa[hld.top[x]];
        }

        if (hld.dep[x] > hld.dep[y])
            swap(x, y);

        res = (res + seg.query(hld.dfn[x], hld.dfn[y]).sum) % mod;
        return res;
    };

    while (m--)
    {
        int op;
        cin >> op;

        if (op == 1)
        {
            ll x, y, z;
            cin >> x >> y >> z;
            pathAdd(x, y, z);
        }
        else if (op == 2)
        {
            int x, y;
            cin >> x >> y;
            cout << pathQuery(x, y) << endl;
        }
        else if (op == 3)
        {
            ll x, z;
            cin >> x >> z;
            seg.rangeApply(hld.dfn[x], hld.dfn[x] + hld.siz[x] - 1, Tag{z});
        }
        else
        {
            int x;
            cin >> x;
            cout << seg.query(hld.dfn[x], hld.dfn[x] + hld.siz[x] - 1).sum << endl;
        }
    }
}

int main()
{
    fastio();

    int T = 1;
    // cin >> T;

    while (T--)
        solve();

    return 0;
}

```

# 笛卡尔树

笛卡尔树可以理解为一种把**数组的下标顺序**和**堆的大小关系**同时编码进一棵二叉树的数据结构。常和单调栈、RMQ、树形DP、区间贡献计算、LCA、一些“以区间最小值/最大值为分界点”的分治问题等内容一起出现。

**笛卡尔树 = 中序遍历保持原数组顺序 + 节点权值满足堆性质**。

## 建树方式

> 例如数组 $[3,2,6,1,9]$，对其建立小根笛卡尔树，由于 $a_4=1$ 是最小值，所以 $4$ 一定是根。左边区间是 $3,2,6$，所以 $2$ 是 $4$ 的左儿子。以此类推，最终建树如下：
>
> ```c++
>         4(1)
>        /    \
>     2(2)    5(9)
>    /   \
> 1(3)   3(6)
> ```
> 
> 可以发现，对上面的树做中序遍历，正好是原数组的下标顺序。

笛卡尔树有一个重要的性质：对于节点 $u$，它左子树中的所有下标都小于 $u$，右子树中的所有下标都大于 $u$，这个性质使得笛卡尔树可以表示数组中的连续区间结构。

根据这个性质，我们可以递归建树。假设当前处理区间 $[l,r]$，设当前处理区间的最小值为 $p$，那么 $p$ 是当前区间的根，$[l,p-1]$ 建左子树，$[p+1,r]$ 建右子树。但这样是很慢的，最坏可能达到 $O(n^2)$。

正确的做法是，使用单调栈 $O(n)$ 地建树。对于**小根笛卡尔树**，维护一个单调递增的栈，我们从左到右处理每个位置 $i$。

> 仍然以 $[3,2,6,1,9]$ 为例，首先向栈里加入 $3$，然后加入 $2$，此时 $3$ 不可能是 $2$ 的祖先，所以弹掉 $3$，现在 $2$ 会成为 $3$ 的父亲，所以从下标角度 `ls[2] = 1`，栈变成 $2$。加入 $6$ 时，$6$ 可以成为 $2$ 的右儿子，即 `rs[2] = 3`，栈变成 $2,6$。加入 $1$ 时，弹掉 $6,2$，被弹出的节点中，最后弹出的 $2$ 会成为 $1$ 的左儿子，即 `ls[4] = 2`。加入 $9$ 后，直接成为 $1$ 的右儿子。

单调栈维护当前笛卡尔树的右链。插入新节点 $i$ 时，把右链末尾所有比 $a_i$ 大的节点弹掉，最后弹出的节点作为 $i$ 的左儿子，而弹完后剩下的栈顶把 $i$ 作为右儿子。

> [!NOTE]
>
> 作为左儿子的原因是，前面弹出的节点下标都比新来的节点 $i$ 要小，为了满足中序遍历的性质，必须在 $i$ 的左边。

## 性质

数组区间 $[l,r]$ 中的最小值位置是笛卡尔树中节点 $l,r$ 的 $LCA$。

对于笛卡尔树中的任意节点 $u$，它整棵子树对应原数组的某个连续区间 $[L_u,R_u]$。

## Code

```c++
void solve()
{
    int n;
    cin >> n;

    vector<int> a(n + 1);
    for (int i = 1; i <= n; i++)
        cin >> a[i];

    vector<int> ls(n + 1, 0), rs(n + 1, 0), stk;
    for (int i = 1; i <= n; i++)
    {
        int lst = 0;
        while (!stk.empty() && a[stk.back()] > a[i])
            lst = stk.back(), stk.pop_back();

        if (!stk.empty())
            rs[stk.back()] = i;

        if (lst)
            ls[i] = lst;

        stk.push_back(i);
    }
}
```

# 差分约束

差分约束系统，是有很多变量 $x_1,x_2,\dots,x_n$，限制条件基本是 $x_i-x_j\le c$，例如 $\begin{cases} x_2-x_1\le 3\\ x_3-x_2\le 5\\ x_3-x_1\le 10 \end{cases}$。

我们的目标通常是：判断这些条件能否同时满足 / 求一组可行解 / 求某个变量差的最大或最小值

## 原理

考虑一个最短路的性质。假设有边 $u\xrightarrow{w}v$，最短路数组 $dis$ 一定满足 $dis[v]\le dis[u]+w$，移项后 $dis[v]-dis[u]\le w$。

所以我们可以直接对应 $\boxed{x_v-x_u\le c}$ 建边 $\boxed{u\rightarrow v,\quad w=c}$，这就是差分约束的建图思想。

也可以按照最短路的松弛理解，`dis[v] = min(dis[v], dis[u] + c);` 对应 ${x_v\le x_u+c}$，建边 ${u\to v,\ c}$。

> 常见的建边方式：
>
> $x_v-x_u\le c$ 对应 $u\to v,\ c$；
>
> $x_v-x_u\ge c$ 对应 ${v\to u,\ -c}$；
>
> $x_v-x_u=c$ 对应 $\begin{cases} x_v-x_u\le c\\ x_v-x_u\ge c \end{cases}$，即 $u\to v,c$，$v\to u,-c$。

考虑把所有约束条件左右两边相加，可以得到一个性质：**存在负环是差分约束无解的充要条件**。

考虑到原图并不一定是联通的，我们不妨设 $0$ 号点为超级源点，这样方便跑完整张图。

由于存在负权边，使用 $SPFA$ 是比较方便的。

## Code

[R301438252 - 记录详情 - 洛谷](https://www.luogu.com.cn/record/301438252)

```c++
// Problem: Luogu P5960
// Contest: Luogu
// URL: https://www.luogu.com.cn/problem/P5960
// Time: 2026-10-06 14:38:37
#include <bits/stdc++.h>
#include <cassert>
using namespace std;

// clang-format off
#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define fastio() ios::sync_with_stdio(0); cin.tie(0); cout.tie(0);
#define eb emplace_back
// clang-format on

using ll = long long;
using ld = long double;
using ull = unsigned long long;
using pii = pair<int, int>;
using pdd = pair<double, double>;
using pll = pair<long long, long long>;
using i128 = __int128;

const int dx[] = {-1, 0, 1, 0, -1, 1, 1, -1};
const int dy[] = {0, 1, 0, -1, 1, 1, -1, -1};
const int inf = 0x3f3f3f3f;
const int N = 0;
const ll INF = 4e18;

mt19937 rnd(chrono::steady_clock::now().time_since_epoch().count());
int rand(int l, int r)
{
    return uniform_int_distribution<int>(l, r)(rnd);
}

void solve()
{
    int n, m;
    cin >> n >> m;

    vector<vector<pii>> g(n + 1);
    for (int i = 1, v, u, w; i <= m; i++)
        cin >> v >> u >> w, g[u].eb(v, w);

    for (int i = 1; i <= n; i++)
        g[0].eb(i, 0);

    queue<int> q;
    vector<int> cnt(n + 1), dis(n + 1, inf);
    vector<bool> vis(n + 1, false);
    bool fl = false;

    dis[0] = 0, cnt[0] = 0, q.push(0), vis[0] = true;
    while (!q.empty())
    {
        auto u = q.front();
        q.pop(), vis[u] = false;

        for (auto [v, w]: g[u])
        {
            if (dis[v] > dis[u] + w)
            {
                dis[v] = dis[u] + w, cnt[v] = cnt[u] + 1;

                if (!vis[v])
                    vis[v] = true, q.push(v);
            }

            if (cnt[v] > n)
            {
                fl = true;
                goto end;
            }
        }
    }

end:
    if (fl)
        cout << "NO" << endl;
    else
    {
        for (int i = 1; i <= n; i++)
            cout << dis[i] << " \n"[i == n];
    }
}

int main()
{
    fastio();

    int T = 1;
    // cin >> T;

    while (T--)
        solve();

    return 0;
}

```

# 树上拓扑序计数

树上拓扑序计数的核心思想是将整棵树的合法拓扑序，拆分为各棵子树内部的合法拓扑序，以及不同子树之间的排列交错方案。

这类问题有一个公式：$\boxed{ans=\frac{n!}{\displaystyle\prod_{u=1}^n siz[u]}}$，称作树的钩长公式。

## 原理

我们考虑拓扑序的一个规律，就是在同一棵有根树中，根节点一定是拓扑序里的第一个节点，但是根节点不同子树之间的节点，往往没有先后限制，从这一点入手。

假设一棵树的根为 $u$，它有三棵子树 $A,B,C$，大小分别为 $s_1=2,s_2=3,s_3=1$。整棵树 $siz[u]=1+2+3+1=7$，有七个位置。

首先根节点一定排在第一个位置，剩余 $6$ 个位置可以分配给三棵子树。我们先考虑：不同子树之间是可以相互排列的。也就是将 $6$ 个位置分配给长度分别为 $2,3,1$ 的三个序列，一共有多少种分配方式。答案是 $\binom{6}{2}\binom{4}{3}\binom{1}{1}=\frac{6!}{2!3!1!}=60$。

一般地，若根节点的儿子为 $v_1,v_2,\ldots,v_k$，其子树大小为 $s_1,s_2,\ldots,s_k$，那么交错方案数为 $\boxed{\frac{(siz[u]-1)!}{s_1!s_2!\cdots s_k!}}$。

每棵子树内部本身也有多个合法拓扑序，这可以通过一种树形 $DP$ 的方式描述。设 $dp[u]$ 为以 $u$ 为根的子树合法拓扑序数量，那么 $\boxed{dp[u]=\frac{(siz[u]-1)!}{\displaystyle\prod_{v\in son(u)}siz[v]!}\prod_{v\in son(u)}dp[v]}$。

由于所有的 $dp[v]$ 也都满足公式 $dp[v]=\frac{siz[v]!}{\displaystyle\prod_{x\in subtree(v)}siz[x]}$，代入上面式子里，可以发现所有儿子的 $siz[v]!$ 都被约掉了，得到 $dp[u]=\frac{(siz[u]-1)!}{\displaystyle\prod_{x\in subtree(u),x\ne u}siz[x]}$。再把分子分母同时乘上 $siz[u]$，有 $dp[u]=\frac{siz[u]!}{\displaystyle\prod_{x\in subtree(u)}siz[x]}$。

综上，对于一棵有 $n$ 个节点的有根树，$\boxed{ans=\frac{n!}{siz[1]siz[2]\cdots siz[n]}}$。

## 题目

[F-Permutation of RBS_牛客小白月赛138](https://ac.nowcoder.com/acm/contest/141374/F) 通过代码：[代码查看](https://ac.nowcoder.com/acm/contest/view-submission?submissionId=84934330)

# 点分治

点分治是算法竞赛中处理树上路径统计问题的重要算法，尤其适合以下类型：

- 树上有多少条路径满足某个条件？
- 是否存在一条长度恰好为 \(k\) 的路径？
- 所有满足条件的路径中，最短或最长的路径是多少？
- 树上某些点的状态发生变化，如何快速查询距离信息？

点分治的思想是：**每次找到当前树的重心，先处理经过重心的路径，然后删除重心，对剩余的连通块递归处理**。

## 前置知识（树的重心）

对于一棵有 \(n\) 个节点的树，删除某个节点 \(u\) 后，原树可能分裂成若干个连通块。

定义 $f(u)$ 为删除节点 $u$ 后，树上剩余的各个连通块的最大值。使 $f(u)$ 最小的点就是树的重心。

树的重心有一个非常重要的性质：**删除重心后，所有剩余连通块的大小都不会超过原树节点数的一半**。

## 点分治的思想

对于树上的一条简单路径 $u\to v$，考虑两种情况，一种是路径经过重心 $c$，一种是路径不经过重心 $c$。

经过重心 $c$ 的距离可以转化为 ${dis(u,v)=dis(u,c)+dis(c,v)}$，不经过重心的路径，它的两个端点一定在删除 $c$ 后的同一个连通块中。因此可以递归处理那个连通块，重新收集信息、找到重心、统计答案。

由于连通块的大小会不断折半，因此点分治的递归深度是 $O(\log n)$ 的。

## 题目

24南京 G：[Binary Tree - 题目 - QOJ.ac](https://qoj.ac/contest/1828/problem/9570)

# 割点与桥（无向图 Tarjan）

[gpt 对话链接](https://chatgpt.com/share/6af1f5ea-9068-83ec-9f99-1bb7935eb85b)

割点与桥的定义不做说明。简单来说，一个是点，一个是边，删除他们都会让原图的连通性增加。

## 思路

首先，在无向图的 `Tarjan` 里，`dfn[u]` 的定义仍然是 $DFS$ 第一次访问节点 $u$ 的时间戳，但 `low[u]` 的定义有所不同。

`low[u]` 表示：从 \(u\) 的 DFS 子树中某个节点出发，允许经过若干条 DFS 树边向下，再**经过至多一条返祖边**，所能到达的最小 `dfn` 值。也可以描述为：不经过 \(x\) 与父节点之间的那条 DFS 树边，\(x\) 的整棵子树最早能够回到哪个祖先。

> 在无向图的 DFS 树中，我们把边分成两种。一种叫树边，是 DFS 首次访问新节点时使用的边；一种叫返祖边，是连接某个节点和它的祖先的非树边。

![](https://img.hailuo4ever.com/notebook_graph/tarjan_1.png)

对于 $DFS$ 树中的节点 $u$，遍历它的邻居 $v$。

第一种情况：$v$ 没有访问过，此时说明这条边 $(u,v)$ 一定是树边，先 $DFS$ 到 $v$，然后更新 $low$ 值：$\operatorname{low}[u] =\min(\operatorname{low}[u],\operatorname{low}[v])$。

第二种情况：$v$ 已经访问过，且 $(u,v)$ 不是进入 $u$ 的那条父边。此时利用返祖边更新：$\operatorname{low}[u]=\min(\operatorname{low}[u],\operatorname{dfn}[v])$。

| 边类型   | 代码                           | 含义                       |
| -------- | ------------------------------ | -------------------------- |
| DFS 树边 | `low[x] = min(low[x], low[y])` | 继承子树能追溯到的最早祖先 |
| 返祖边   | `low[x] = min(low[x], dfn[y])` | 只能直接到达这条边的终点   |

接下来，我们根据 `low[v]` 和 `dfn[v]` 的大小关系，判断割点与桥。

**桥的判定条件是：$\boxed{\operatorname{low}[v]>\operatorname{dfn}[u]}$，这个判断只对 $DFS$ 树边进行**。

> [!TIP]
>
> 如果 `low[v] < dfn[u]`，说明 \(v\) 的子树能通过返祖边到达 \(u\) 的某个祖先。
>
> 如果 `low[v] == dfn[u]`，说明 \(v\) 的子树能通过返祖边回到 \(u\)。
>
> 如果 `low[v] > dfn[u]`，说明 \(v\) 的子树无法通过返祖边回到 \(u\) 或更高的祖先。

**割点的判定条件是：当 $u$ 不是 $DFS$ 树的根节点时 $\boxed{\operatorname{low}[v]\ge\operatorname{dfn}[u]}$，是根节点时，$DFS$ 树子节点数量需要 $\ge 2$**。

> [!TIP]
>
> 判定割点时我们需要考虑，节点 $v$ 的子树能否通过返祖边到达 $u$ 的祖先，从而绕过被删除的节点 $u$。
>
> 那么显然如果 ${\operatorname{low}[v]\ge\operatorname{dfn}[u]}$，就说明 $u$ 是一个割点，因为此时 $u$ 已经被删了，哪怕 $u$ 的子树可以回到 $u$，也没有意义了。
>
> 由于根节点并没有父节点，也没有祖先，就需要特判一下。不难发现，如果根节点子节点数量比 $1$ 大，就一定会让图增加连通分量。

## 模板

> [!NOTE]
>
> 存储边编号是为了解决重边的问题，也可以处理一些特殊输出，或者求边双时用。

### Struct

```c++
struct CutBridge
{
    int n, cur, cnt;
    vector<vector<pii>> g;
    vector<int> dfn, low, cut;
    vector<pii> bridge;

    CutBridge() {}
    CutBridge(int n)
    {
        init(n);
    }

    void init(int n)
    {
        this->n = n;
        g.assign(n + 1, {});
        dfn.assign(n + 1, -1);
        low.resize(n + 1);
        cut.assign(n + 1, 0);
        bridge.clear();
        cur = cnt = 0;
    }

    void addEdge(int u, int v)
    {
        g[u].eb(v, cnt);
        g[v].eb(u, cnt++);
    }

    void dfs(int u, int pe)
    {
        dfn[u] = low[u] = cur++;
        int son = 0;

        for (auto [v, e]: g[u])
        {
            if (e == pe)
                continue;

            if (dfn[v] == -1)
            {
                son++;
                dfs(v, e);
                low[u] = min(low[u], low[v]);

                // 割点（非根节点）
                if (pe != -1 && low[v] >= dfn[u])
                    cut[u] = 1;

                // 桥
                if (low[v] > dfn[u])
                    bridge.eb(u, v);
            }
            else
                low[u] = min(low[u], dfn[v]);
        }

        // 割点（根节点）
        if (pe == -1 && son >= 2)
            cut[u] = 1;
    }

    vector<int> work()
    {
        for (int i = 1; i <= n; i++)
            if (dfn[i] == -1)
                dfs(i, -1);

        return cut;
    }
};

// 1-indexed
// CutBridge cb(n);
// cb.addEdge(u, v);
// auto cut = cb.work();
// auto bridge = cb.bridge;
```

### Lambda

```c++
vector<int> dfn(n + 1, -1), low(n + 1), cut(n + 1);
vector<pii> bridges;
int cur = 0;

auto tarjan = [&](auto &&self, int x, int inEdge) -> void
{
    dfn[x] = low[x] = cur++;
    int child = 0;

    for (auto [y, id]: g[x])
    {
        if (id == inEdge)
            continue;

        if (dfn[y] == -1)
        {
            child++;
            self(self, y, id);
            low[x] = min(low[x], low[y]);

            if (inEdge != -1 && low[y] >= dfn[x])
                cut[x] = 1;

            if (low[y] > dfn[x])
                bridges.eb(x, y);
        }
        else
            low[x] = min(low[x], dfn[y]);
    }

    if (inEdge == -1 && child >= 2)
        cut[x] = 1;
};

for (int i = 1; i <= n; i++)
    if (dfn[i] == -1)
        tarjan(tarjan, i, -1);

```

# Kruskal 重构树

Kruskal 重构树（Kruskal Reconstruction Tree）是一个建立在 Kruskal 算法、并查集和 LCA 基础上的图论算法。

它的主要用途是：**解决瓶颈路问题**，例如从 $u$ 到 $v$ 的所有路径中，求最大边权的最小值或最小边权的最大值；或者是**解决带边权限制的连通性问题**，例如只允许经过边权不超过 $x$ 的边，从 $u$ 出发最多能到达哪些点。

相比普通的 Kruskal 算法，Kruskal 重构树不仅能得到生成树，还能把整个连通块的合并过程保存下来。

## 最小瓶颈路问题

给定一张带权无向图，对于每组询问 $(u,v)$，求 ${\min_{P:u\to v}\ \max_{e\in P}w(e)}$。

我们需要知道一个结论：**原图两点间的最小瓶颈值，等于最小生成树上这两点之间唯一路径的最大边权**。

> 考虑如何证明这个结论。假设最小生成树 $T$ 上从 $u$ 到 $v$ 的路径中最大边权为 $W$，显然可以发现 $f(u,v) \le E$。至于 $f(u,v) \ge W$，我们可以使用反证法。假设我们删掉 $W$ 这条边，考虑一个重要性质：所有连接 $A,B$ 的原图边，它的边权一定不可能小于 $W$，因此任意路径的长度肯定比 $W$ 大。

朴素的做法是先求出最小生成树，然后使用 $LCA$ 维护路径上最大边权。

我们使用 `Kruskal` 重构树后，答案直接是 $LCA(u,v)$ 的点的点权。

## 思路

> [!NOTE]
>
> **该算法的核心是：每次 Kruskal 合并两个连通块时，新建一个虚点，让这个虚点连接两个连通块的根节点，成为两个连通块的父亲，并把当前边权赋给这个虚点**。

像普通 `Kruskal` 一样，我们在合并边的时候，把原始点当作新树的叶子。每次合并的时候我们建一个虚点，然后把左右两侧的并查集根节点连到新建的这个虚点上。

注意新虚点连接的是两个连通块的根，而不一定是原图这条边的两个端点。

## 重构树的性质

1. 原始点都是叶子，虚点都是内部点，原图如果有 $n$ 个节点，最终节点总数就是 $2n-1$。每个虚点恰好有两个儿子，因此它是一棵二叉树。如果原图不连通，最后得到的是一片二叉森林。
2. 点权具有类似大根堆的性质，即从叶子到根的点权单调不降。因为我们是按照边权从小到大建树的，通常情况下，原始节点（叶子）的点权不参与比较，在边权非负的情况下，可以将点权初始化成 $0$。
3. 两点的 $LCA$ 点权就是最小瓶颈值。可以将整个建树过程看作一个逐渐放宽边权限制的过程。
4. 一个虚点的子树对应某个边权阈值下的连通块。假设我们只允许经过 $w(e) \le x$ 的边，对于原始节点 $u$，从它开始不断向父亲跳，只要父亲的点权不超过 $x$，就可以继续向上。设最终找到的最高祖先为 $p$，那么 $p$ 子树中所有原始节点就是 $u$ 在边权限制 $x$ 下能够到达的节点。由于点权单调，可以通过倍增在 $O(\log n)$ 时间内找到这个祖先。

> [!TIP]
>
> 以上均以最小生成树为例，最大生成树的性质与结论全部反过来即可。

## Code

```c++
struct KruskalTree
{
    struct Edge
    {
        int u, v;
        ll w;
    };

    int n, tot, lg;
    vector<int> dsu, dep, rt;
    vector<ll> val;
    vector<vector<int>> son, fa;

    int find(int x)
    {
        if (dsu[x] == x)
            return x;
        return dsu[x] = find(dsu[x]);
    }

    // maximum = false: 最小生成树重构
    // maximum = true : 最大生成树重构
    KruskalTree(int n, vector<Edge> edges, bool maximum = false) : n(n), tot(n)
    {
        int N = 2 * n + 1;

        dsu.resize(N);
        iota(dsu.begin(), dsu.end(), 0);

        val.assign(N, 0);
        son.resize(N);

        sort(all(edges), [&](const Edge &a, const Edge &b) { return maximum ? a.w > b.w : a.w < b.w; });

        for (auto [u, v, w]: edges)
        {
            u = find(u), v = find(v);

            if (u == v)
                continue;

            ++tot;
            val[tot] = w, son[tot].eb(u), son[tot].eb(v);
            dsu[u] = dsu[v] = tot;
        }

        lg = 1;
        while ((1 << lg) <= tot)
            lg++;

        dep.assign(tot + 1, 0);
        rt.assign(tot + 1, 0);
        fa.assign(tot + 1, vector<int>(lg));

        auto dfs = [&](auto &&self, int u, int p, int root) -> void
        {
            dep[u] = dep[p] + 1;
            rt[u] = root;

            fa[u][0] = p;

            for (int j = 1; j < lg; j++)
                fa[u][j] = fa[fa[u][j - 1]][j - 1];

            for (int v: son[u])
                self(self, v, u, root);
        };

        for (int i = 1; i <= tot; i++)
        {
            if (find(i) == i)
                dfs(dfs, i, 0, i);
        }
    }

    int lca(int u, int v) const
    {
        if (dep[u] < dep[v])
            swap(u, v);

        int d = dep[u] - dep[v];

        for (int j = 0; j < lg; j++)
            if ((d >> j) & 1)
                u = fa[u][j];

        if (u == v)
            return u;

        for (int j = lg - 1; j >= 0; j--)
        {
            if (fa[u][j] != fa[v][j])
            {
                u = fa[u][j];
                v = fa[v][j];
            }
        }

        return fa[u][0];
    }

    // 不连通返回 -1；同一点返回 0
    ll query(int u, int v) const
    {
        if (rt[u] != rt[v])
            return -1;

        if (u == v)
            return 0;

        return val[lca(u, v)];
    }
};

// vector<KruskalTree::Edge> edges(m);
// KruskalTree tr(n, edges);

```

# 边双连通分量（EBCC）

## 基本概念

在一张无向图中，如果两个不同的顶点 $u,v$ 之间**存在至少两条没有公共边的路径**，那么称这两个顶点**边双连通**。

一个边双连通分量，就是一个极大的边双连通顶点集合。单独一个顶点也可以构成一个边双连通分量。

> [!TIP]
>
> EBCC 与桥的关系；一个 EBCC 内部一定不存在桥，连接两个不同 EBCC 的边一定是桥。
>
> 所以可以将 EBCC 理解成：桥将整张图分割成几个连通块，这些连通块就是 EBCC。

## 求解方法

有两种写法，一种是先跑 `Tarjan` 找到所有桥，然后 `DFS` 求删掉桥后的连通块；一种是利用 `Tarjan` 和栈，在一次 `DFS` 中直接求 `EBCC`。

我们知道桥的判断方式是对于 `DFS` 树中的一条树边 $(u,v)$，满足 $low[v]>dfn[u]$。可以采用类似于 $SCC$ 的方式，使用栈来划分 `EBCC`。

```c++
if (dfn[x] == low[x])
{
    int y;
    do
    {
        y = stk.back();
        bel[y] = cnt;
        stk.pop_back();
    } while (y != x);
    cnt++;
}
```

当满足 `low[u] == dfn[u]` 时，说明 $u$ 的 $DFS$ 子树无法通过返祖边到达 $u$ 的严格祖先，此时如果 $u$ 有父亲，那么连接 $u$ 与父亲的树边是桥；如果 $u$ 是 $DFS$ 根，那么它本身就是当前连通块的起点。因此可以把从栈顶到 $u$ 的所有尚未归属于某个 `EBCC` 的节点弹出，放入同一个 `EBCC`。

## Code

```c++
struct EBCC
{
    int n, m = 0, timer = 0, cnt = 0;

    vector<vector<pii>> g;
    vector<pii> edges;
    vector<int> dfn, low, bel, stk, isBridge;

    EBCC(int n) : n(n)
    {
        g.resize(n + 1);
        edges.resize(1);
        dfn.resize(n + 1);
        low.resize(n + 1);
        bel.resize(n + 1);
        isBridge.resize(1);
    }

    void addEdge(int u, int v)
    {
        ++m;
        g[u].eb(v, m);
        g[v].eb(u, m);
        edges.eb(u, v);
        isBridge.eb(0);
    }

    vector<int> work()
    {
        timer = cnt = 0;
        stk.clear();

        fill(all(dfn), 0);
        fill(all(low), 0);
        fill(all(bel), 0);
        fill(all(isBridge), 0);

        auto dfs = [&](auto &&self, int u, int pe) -> void
        {
            dfn[u] = low[u] = ++timer;
            stk.eb(u);

            for (auto [v, id]: g[u])
            {
                if (id == pe)
                    continue;

                if (!dfn[v])
                {
                    self(self, v, id);
                    low[u] = min(low[u], low[v]);

                    if (low[v] > dfn[u])
                        isBridge[id] = 1;
                }
                else if (dfn[v] < dfn[u])
                    low[u] = min(low[u], dfn[v]);
            }

            if (dfn[u] == low[u])
            {
                ++cnt;
                while (true)
                {
                    int v = stk.back();
                    stk.pop_back();
                    bel[v] = cnt;

                    if (v == u)
                        break;
                }
            }
        };

        for (int i = 1; i <= n; i++)
            if (!dfn[i])
                dfs(dfs, i, 0);

        return bel;
    }

    struct Graph
    {
        int n;
        vector<vector<int>> g;
        vector<pii> edges;
        vector<int> siz, cnte;
    };

    Graph compress()
    {
        Graph res;
        res.n = cnt;
        res.g.resize(cnt + 1);
        res.siz.resize(cnt + 1);
        res.cnte.resize(cnt + 1);

        for (int i = 1; i <= n; i++)
            res.siz[bel[i]]++;

        for (int i = 1; i <= m; i++)
        {
            auto [u, v] = edges[i];
            int x = bel[u], y = bel[v];

            if (x == y)
                res.cnte[x]++;
            else
                res.edges.eb(x, y), res.g[x].eb(y), res.g[y].eb(x);
        }

        return res;
    }
};

```

# Johnson 全源最短路

Johnson 算法是一种用于求解**带负权边的有向图的全源最短路**的算法，要求图中不存在负权环。

核心思想是，通过在虚拟原点上做一次 `SPFA` 对原图边权重新赋值，将所有边权转化成非负数，同时保持最短路径的相对关系，然后以每个点为起点跑 `Dijkstra`。

## 思路

我们首先不能简单的给所有边权直接加一个正数。因为不同路径所经过的边数不同，增加的权值也应当不同。

因此我们需要找到一种修改方式，使得对于起点和终点相同的任意两条路径，它们增加的权值完全相同。

我们为每个点 $u$ 定义一个权值 $h_u$，称为**势能（potential）**。对于原图中的一条边 $u\xrightarrow{w(u,v)}v$，我们修改其边权为 $\boxed{w'(u,v)=w(u,v)+h_u-h_v}$。

> 这种修改方式，无论一条路径经过多少个点，无论中间经过哪些点，最终增加的权值都只与起点和终点有关。

现在我们希望 $w'(u,v)=w(u,v)+h_u-h_v\geq 0$，移项可以得到 ${h_v\leq h_u+w(u,v)}$。这实际上是差分约束的标准形式，**如果想保证这个式子成立，就需要 $h_u$ 已经是某个源点到 $u$ 的最短路**。

所以，我们**构造 $h_u$ 为某个源点到 $u$ 的最短路距离**。而由于原图中的点不一定能到达所有其他点，会导致不可达的点的 $h_u$ 为无穷大，因此**新建一个虚拟源点 $0$，向原图所有点连一条权值为 $0$ 的有向边**。

`SPFA` 会在过程中判断有无负环。由于原路径不可达的点，重新给权值后仍然不可达，所以特判一下无穷大的还原操作。求出新图的最短路后记得还原，即 ${d_{s,t}=d'_{s,t}-h_s+h_t}$。

## Code

```c++
void solve()
{
    int n, m;
    cin >> n >> m;

    vector<vector<pll>> g(n + 1);
    for (int i = 1, u, v, w; i <= m; i++)
        cin >> u >> v >> w, g[u].eb(v, w);

    for (int i = 1; i <= n; i++)
        g[0].eb(i, 0);

    vector<ll> h(n + 1, INF);
    h[0] = 0;

    auto spfa = [&](void) -> bool
    {
        vector<int> cnt(n + 1), vis(n + 1);
        queue<int> q;

        q.push(0);

        while (!q.empty())
        {
            auto u = q.front();
            q.pop();

            vis[u] = false;

            for (const auto &[v, w]: g[u])
            {
                if (h[v] > h[u] + w)
                {
                    h[v] = h[u] + w, cnt[v] = cnt[u] + 1;
                    if (cnt[v] >= n + 1)
                        return false;

                    if (!vis[v])
                        vis[v] = true, q.push(v);
                }
            }
        }

        return true;
    };

    if (!spfa())
    {
        cout << -1 << endl;
        return;
    }

    for (int u = 1; u <= n; u++)
    {
        for (auto &[v, w]: g[u])
            w += h[u] - h[v];
    }

    auto dijkstra = [&](int st) -> vector<ll>
    {
        vector<ll> dis(n + 1, INF);
        priority_queue<pll, vector<pll>, greater<pll>> pq;

        pq.emplace(0, st), dis[st] = 0;

        while (!pq.empty())
        {
            auto [d, u] = pq.top();
            pq.pop();

            if (d != dis[u])
                continue;

            for (auto [v, w]: g[u])
            {
                if (dis[v] > dis[u] + w)
                    dis[v] = dis[u] + w, pq.emplace(dis[v], v);
            }
        }

        for (int u = 1; u <= n; u++)
        {
            if (dis[u] != INF)
                dis[u] += h[u] - h[st];
        }

        return dis;
    };

    for (int u = 1; u <= n; u++)
    {
        auto dis = dijkstra(u);

        ll res = 0;
        for (int v = 1; v <= n; v++)
            res += v * (dis[v] == INF ? inf : dis[v]);

        cout << res << endl;
    }
}

```

# 网络流基础

## 基本概念

**源点与汇点**：网络流可以看作源点要经过有向图中的管道边，向汇点输送水源。**源点的水源是无限的**，考虑到汇点的水流数量。

**容量与流**：对于网络流中的一条边 $(u,v)$，$c(u,v)$ 表示这条边的**容量（Capacity），表示一条边最多可以通过多少流量**；$f(u,v)$ 表示这条边的**流（Flow），表示实际通过了多少流量**。

**合法流**：一个合法的流需要满足两个条件：${0\leq f(u,v)\leq c(u,v)}$，即一条边的实际流量不能为负且不能超过其容量；对于除了源点和汇点的点，有 ${ \sum_{(v,u)\in E}f(v,u) = \sum_{(u,v)\in E}f(u,v) }$。因为中间的点并不生产或消耗水源。

**流量**：定义**整个网络的流量为源点的净流出量**，即 $|f|= \sum_{(s,v)\in E}f(s,v) - \sum_{(v,s)\in E}f(v,s)$。由于流量守恒，它也等于汇点流入的总量。最大流问题就是找到一种流量分配方案，使得整个网络的流量最大。

**瓶颈容量与剩余容量**：对于一条路径 $P$，它还能增加的最大流量为 ${ \Delta=\min_{(u,v)\in P} \big(c(u,v)-f(u,v)\big) }$。把这个 $\Delta$ 叫做瓶颈容量，含义是路径上最小的剩余容量。**我们一般关注某条边的剩余流量，即当这条边已经有了 $k$ 个流量时，最多还能加多少才能达到他的容量**。

**残量网络**：在求最大流时，需要“反悔”某些流量，我们一般使用反向边来做这个操作。原始网络是固定的，不一定存在反向边，我们使用**残量网络**来进行网络流。在残量网络中，正向边权表示还能增加多少流量，反向边权表示还能撤销多少流量。注意如果原图本身就有两条边，就应该在残量网络上建四条边。

**增广路**：在残量网络中一条从源点 $s$ 到汇点 $t$，且所有边的残余容量均大于 $0$ 的简单路径。一次增广操作一般指将这条增广路的瓶颈容量加到整张图的流上。

## Ford-Fulkerson

Ford-Fulkerson 是一种增广方法，为最大流提供了基础解法框架。他的思想是：**只要残量网络中还存在增广路，就不断进行增广**。

### 正确性证明

结论一：每次增广都能得到一个合法的流，并且使总流量增加。

> 假如我们找到了一条合法增广路，他一定会使总流量增加一个正数。且由于原始流存在上界，因此寻找增广路的过程一定不会无限进行。

结论二：不存在增广路时一定达到最大流。

> 证明类似于最大流最小割定理。

### Code

实现 FF 的方式很多，这里贴一个朴素的 DFS 实现。

```c++
auto dfs = [&](auto &&self, int u, ll flow) -> ll
{
    if (u == t)
        return flow;

    vis[u] = true;

    for (auto id: g[u])
    {
        int v = e[id].to;

        if (vis[v] || e[id].cap == 0)
            continue;

        ll res = self(self, v, min(flow, e[id].cap));

        if (res > 0)
        {
            e[id].cap -= res;
            e[id ^ 1].cap += res;
            return res;
        }
    }

    return 0;
};
```

## Edmonds-Karp

Edmonds-Karp（简称 EK）算法是在 Ford-Fulkerson 方法的基础上，对增广路的选择策略进行改进得到的最大流算法。

Ford-Fulkerson 存在一个问题：时间复杂度 $O(mF)$ 依赖于最大流的数值 $F$。EK 使用 BFS 进行优化，将时间复杂度变成了 $O(nm^2)$。 EK 对此进行了优化，**它的核心思想是：每次在残量网络中选择一条经过边数最少的增广路**。常用的实现方式是 BFS。

> [!NOTE]
>
> EK 不能保证在所有情况下都比 FF 更快，但真正能够保证的性质是：**随着不断增广，残量网络中从源点出发的最短距离不会减小**。这个性质使我们能够证明 EK 的增广次数具有一个与流量数值无关的上界。

我们考虑如何实现。因为 DFS 可以通过回溯自动找出整条路径，但 BFS 不能，所以我们需要额外维护一些信息。

定义 `pre[v]` 表示第一次访问到节点 $v$ 时，经过的那条残量边的编号。**记录边编号是因为，点与点之间可能有重边，所以记录边的信息是保证准确的**。

定义 `f[v]` 表示从源点到 $v$ 的路径上的最小残余容量，注意源点的 `f[u]` 是正无穷。当 BFS 找到汇点后，`f[t]` 即为本次增广路的瓶颈容量。

### 正确性证明

一个结论是，**EK 算法在不断增广的过程中，所有节点与源点的最短距离都只会保持不变或者增加**。

我们再考虑一个问题，假设某次增广中，边 $u\to v$ 成为了瓶颈边（剩余容量本轮减少到 $0$ 的边），那么这条边如果想再次拥有正残余容量，一定是有一次增广经过了它的反向边 $v\to u$。由于上面距离单调性的结论，${d'(u)\geq d(u)+2}$。任何可达节点在最短路中的距离最多为 $n-1$，因此一条残量边不可能无限次地饱和、恢复、再饱和。每次恢复时，其起点距离至少增加 2，所以每条残量边最多成为 $O(n)$ 次瓶颈边。

总增广次数最多为 $O(nm)$，每次 BFS 增广通常需要 $O(m)$，总时间复杂度 $O(nm^2)$。

### Code

```c++
// Problem: Luogu P3376 (EK)
// Contest: Luogu
// URL: https://www.luogu.com.cn/problem/P3376
// Time: 2026-12-17 23:23:43

struct Edge
{
    int to;
    ll cap;
};

void solve()
{
    int n, m, s, t;
    cin >> n >> m >> s >> t;

    vector<Edge> e;
    vector<vector<int>> g(n + 1);

    auto addEdge = [&](int u, int v, int w) -> void
    {
        g[u].eb(e.size()), e.eb(v, w);
        g[v].eb(e.size()), e.eb(u, 0);
    };

    for (int i = 1, u, v, w; i <= m; i++)
        cin >> u >> v >> w, addEdge(u, v, w);

    vector<ll> pre(n + 1, -1), f(n + 1);
    auto bfs = [&](void) -> ll
    {
        queue<int> q;
        q.push(s);

        fill(begin(pre), end(pre), -1), fill(begin(f), end(f), 0);
        f[s] = INF, pre[s] = -2;

        while (!q.empty())
        {
            auto u = q.front();
            q.pop();

            if (u == t)
                break;

            for (auto id: g[u])
            {
                ll v = e[id].to, mx = e[id].cap;
                if (pre[v] == -1 and mx > 0)
                {
                    pre[v] = id;
                    f[v] = min(f[u], mx);
                    q.push(v);
                }
            }
        }
        return f[t];
    };

    ll res = 0;
    while (ll flow = bfs())
    {
        int ptr = t;
        while (ptr != s)
        {
            e[pre[ptr]].cap -= flow;
            e[pre[ptr] ^ 1].cap += flow;
            ptr = e[pre[ptr] ^ 1].to;
        }
        res += flow;
    }

    cout << res << endl;
}
```

## Dinic

EK 的缺陷在于，每次 BFS 只会尝试增广一条路径，这样会使 BFS 的次数变得比较多。`Dinic` 对此进行了优化。他的思想是一次 BFS 不只服务于一条增广路，而是一批最短增广路。

### 分层图

`Dinic` 使用分层图来保证复杂度。在残量网络里从源点开始 BFS，定义 $dep[u]$ 表示从源点到 $u$ 经过的最小步数，并定义源点深度为 $0$。

分层图可以看作是**原残量网络的一个临时子图**，需要保证每条边都必须从当前层走到下一层，因此在当前的分层图中只保留残量网络中的这些边。形式化地，对于残量网络中的一条边 $u\to v$，需要同时满足 ${\begin{cases}r(u,v)>0\\\operatorname{dep}[v]=\operatorname{dep}[u]+1\end{cases}}$ 才能被保留。

#### 分层图的性质

1. 一定是一个有向无环图，因为每经过一条边深度严格 $+1$，不可能有环。
2. **分层图中任意一条从源点到汇点的路径，都一定是当前残量网络中的最短增广路**。因为从第 0 层走到第 $k$ 层，恰好需要经过 $k$ 条边。
3. 分层图上如果能走到汇点，一定包含了当前所有的最短增广路。因为最短增广路一定有 $\operatorname{dep}[v]=\operatorname{dep}[u]+1$，而分层图同时保证了这个性质。
4. 在同一轮 BFS 分层下，所有合法边的剩余容量只会减少，不会增加。因为它的反向边不在分层图里。

因此，`Dinic` 实际上通过 BFS 找到了所有最短增广路共有的层次结构。

#### 分层图代码

相比于 EK 为了找到一条增广路维护 `pre` 和 `f` ，`Dinic` 维护 `dep`，得到节点的层次关系。

```c++
auto bfs = [&]() -> bool
{
    fill(dep.begin(), dep.end(), -1);

    queue<int> q;
    q.push(s);
    dep[s] = 0;

    while (!q.empty())
    {
        int u = q.front();
        q.pop();

        for (auto id: g[u])
        {
            int v = e[id].to;

            if (dep[v] != -1 || e[id].cap == 0)
                continue;

            dep[v] = dep[u] + 1;
            q.push(v);
        }
    }

    return dep[t] != -1;
};
```

### 阻塞流

建立分层图之后，我们的目标不再是只寻找一条增广路，而是尽可能利用当前分层图进行增广，直到分层图中不再存在从源点到汇点的可用路径。这样得到的这一批增广流称为**阻塞流**。

我们第一次建立分层图以后，首先不断尝试增广，直到第一张分层图中的所有源点到汇点的路径都已经被流量饱和的边阻断。这些新增的流量构成了一个阻塞流。然后重新计算各点深度，建立新分层图再尝试增广，直到无法再建立分层图。

> [!IMPORTANT]
>
> 注意阻塞流不等于当前分层图的最大流。因为不需要考虑求出每轮分层图的最大流，直接重新 BFS 就可以了。

### 增广路的搜索与优化

> [!IMPORTANT]
>
> 一般使用 DFS 进行。注意 `Dinic` 中的 DFS 不需要全局访问标记。因为首先分层图是个有向无环图，不可能重复访问到某条路径上的节点，其次不同的增广路径肯定可以共享某些中间节点。所以不需要标记。

#### 朴素版

朴素版仍然每次只在分层图上找一条增广路，外层 `while` 不断找分层图，内层 `while` 不断在分层图上增广，直到当前分层图所有源汇路径都被阻断。

```c++
auto dfs = [&](auto &&self, int u, ll flow) -> ll
{
    if (u == t)
        return flow;

    for (auto id: g[u])
    {
        int v = e[id].to;

        if (dep[v] != dep[u] + 1 || e[id].cap == 0) // 不满足分层图性质或没有容量
            continue;

        ll res = self(self, v, min(flow, e[id].cap));

        if (res > 0)
        {
            e[id].cap -= res;
            e[id ^ 1].cap += res;
            return res;
        }
    }

    return 0;
};

ll ans = 0;

while (bfs()) // 不断找分层图
{
    while (ll flow = dfs(dfs, s, INF)) // 不断增广
        ans += flow;
}
```

#### 当前弧优化

在朴素实现中，我们每次来到节点 $u$，都会执行 `for (auto id: g[u])`，也就是从邻接表的第一条边开始枚举。这样的效率是比较低的。

考虑如果我们已经确定了前面有几条边无法再向汇点输送流量，就可以把这些边跳过。实际上是存在这样一个单调性：在固定的分层图中，已经无法增广的边，以后也无法增广。因为正向边的残余容量如果想增加，只能走反向边，而反向边不存在当前的分层图里。

因此对于每个 $u$，我们记录一下当前枚举到的位置 `cur[u]`。遍历时取下标的引用即可。

```c++
for (int &i = cur[u]; i < (int) g[u].size(); i++)
{
    int id = g[u][i];
    ...
}
```

**注意，当前弧只在本轮的分层图内有效**，每次 BFS 开始时记得重置。

#### 多路增广

我们可以让一次 DFS 调用尝试通过多个出边输送流量。

定义 `dfs(self, u, flow)`，其中 $u$ 表示当前所在节点，$flow$ 表示允许从当前节点继续向汇点输送的最大流量。`dfs` 的返回值定义为本次调用实际成功送达汇点的总流量。在外部定义一个 `res` 表示当前 `dfs` 调用中，已经成功输送的总流量。那么我们还可以继续输送的流量即为 `flow - res`。

所以对子节点递归时，传入的流量应该是 `ll f = self(self, v, min(flow - res, e[id].cap));`。表示**既不能超过当前边的残余容量，也不能超过剩余的流量预算**。如果当前节点向汇点输送的流量已经到了 `flow`，说明当前节点已经没有流量额度了，就停下搜索。

#### Code

```c++
auto dfs = [&](auto &&self, int u, ll flow) -> ll
{
    if (u == t)
        return flow;

    ll res = 0;

    for (int &i = cur[u]; i < (int) g[u].size(); i++) // 当前弧
    {
        int id = g[u][i];
        int v = e[id].to;

        if (dep[v] != dep[u] + 1 || e[id].cap == 0)
            continue;

        ll f = self(self, v, min(flow - res, e[id].cap)); // 多路增广

        e[id].cap -= f;
        e[id ^ 1].cap += f;

        res += f;

        if (res == flow)
            return res;
    }

    return res;
};
```

### 正确性证明

EK 中有一个性质是，对于每次增广，节点到源点的最短距离单调不减。

`Dinic` 有一个更强的性质是：**每求完一个阻塞流，下一次 BFS 中汇点的最短距离一定严格增加，或者汇点变得不可达**。

假设当前分层图中汇点的深度为 $k$，那么所有长度为 $k$ 的增广路都属于当前分层图。求出阻塞流后，这些路径全部被阻断，因此在下一轮 BFS 里，源点到汇点如果可达的话，最短简单路径的长度严格增大，而这个长度最大只有 $n-1$，因此 `Dinic` 最多成功增广 $O(n)$ 次。

对于同一张分层图，使用当前弧跳过无用边产生的开销为 $O(m)$，一次增广的开销最多 $O(n)$，因此一张分层图求阻塞流的时间复杂度为 $O(nm)$。

由于最多成功增广 $O(n)$ 次，因此总时间复杂度为 $O(n^2m)$。

### 结构体模板

```c++
struct Dinic
{
    struct Edge
    {
        int v;
        ll cap;
    };

    int n;
    vector<vector<int>> g;
    vector<Edge> e;
    vector<int> dep, cur;

    Dinic(int n)
    {
        this->n = n;
        g.resize(n + 1);
        dep.resize(n + 1);
        cur.resize(n + 1);
    }

    void addEdge(int u, int v, ll cap)
    {
        g[u].emplace_back(e.size());
        e.emplace_back(Edge{v, cap});

        g[v].emplace_back(e.size());
        e.emplace_back(Edge{u, 0});
    }

    bool bfs(int s, int t)
    {
        fill(dep.begin(), dep.end(), -1);

        queue<int> q;
        q.emplace(s);
        dep[s] = 0;

        while (q.size())
        {
            int u = q.front();
            q.pop();

            if (u == t)
                return true;

            for (auto id: g[u])
            {
                auto [v, cap] = e[id];

                if (cap > 0 && dep[v] == -1)
                {
                    dep[v] = dep[u] + 1;
                    q.emplace(v);
                }
            }
        }

        return dep[t] != -1;
    }

    ll dfs(int u, int t, ll flow)
    {
        if (u == t)
            return flow;

        ll res = 0;

        for (int &i = cur[u]; i < (int) g[u].size(); i++)
        {
            int id = g[u][i];

            auto &[v, cap] = e[id];
            if (cap > 0 && dep[v] == dep[u] + 1)
            {
                ll x = dfs(v, t, min(flow - res, cap));

                cap -= x;
                e[id ^ 1].cap += x;
                res += x;

                if (res == flow)
                    return res;
            }
        }

        return res;
    }

    ll maxflow(int s, int t)
    {
        if (s == t)
            return 0;

        ll res = 0;

        while (bfs(s, t))
        {
            fill(cur.begin(), cur.end(), 0);

            while (ll x = dfs(s, t, INF))
                res += x;
        }

        return res;
    }
};

```

## 最大流最小割定理

`Dinic` 研究如何让源点到汇点的流量尽可能大，最大流最小割定理研究的是：如何以最小的代价，使源点和汇点不再连通。

由于最小割的一个非常重要的性质是：每个节点必须属于两个集合之一。因此，很多二元选择问题都可以转化成最小割问题。

### 基本概念

**割**：将网络的所有节点划分到两个集合中，形式化地，有 $X\cup Y=V,\quad X\cap Y=\varnothing$，并要求 $s\in X,\quad t\in Y$，这种划分就称为一个 $s-t$ 割。划分好后，显然如果我们删除所有从 $X$ 指向 $Y$ 的边，源点就不可能到达汇点。

**割的容量**：对于一个割 $(X,Y)$，定义它的容量为 ${C(X,Y)=\sum_{\substack{(u,v)\in E\\u\in X,\ v\in Y}}c(u,v)}$，也就是**所有从集合 $X$ 指向集合 $Y$ 的边的原始容量之和**。注意是单向的。

**最小割**：一个网络中可以存在很多种不同的割，我们希望在所有合法的割中，找到容量最小的那个。形式化地，${\operatorname{MinCut}(s,t)=\min_{\substack{X\cup Y=V\\X\cap Y=\varnothing\\s\in X,\ t\in Y}}C(X,Y)}$。

### 定理内容

最大流最小割定理：对于任意一个具有非负容量的流网络，${\operatorname{MaxFlow}(s,t)=\operatorname{MinCut}(s,t)}$。也就是说：**从源点到汇点能够输送的最大流量，恰好等于将源点与汇点断开所需要切断的最小容量之和**。可以理解成整个网络中限制最大运输能力的一个全局瓶颈。但这个限制不是瓶颈边，而是所有源汇路径共同受到的容量限制。

### 证明

**结论一：任意合法流的值不超过任意割的容量**。即最大流不可能超过最小割。

> 设当前存在一个合法流 $f$，我们任意选择一个割 $(X,Y)$。定义：$F(X,Y)$：所有从 $X$ 指向 $Y$ 的边的实际流量之和。$F(Y,X)$ 反过来。那么整个网络的流量为：${|f|=F(X,Y)-F(Y,X)}$。
>
> 由于所有实际流量非负，有 $F(Y,X)\geq 0$，因此 $|f|\leq F(X,Y)$，又由于容量限制 $F(X,Y)\leq Cap(X,Y)$。将两个不等式合并，有 ${|f|\leq Cap(X,Y)}$。
>
> 这个不等式对任意合法流 $f$ 和任意割 $(X,Y)$ 都成立，因此显然合法流中最大的流与任意割中最小的割同样满足这个不等式。
>
> 因此有 ${\operatorname{MaxFlow}\leq\operatorname{MinCut}}$。

**结论二：一定存在一个割，其容量恰好等于最大流**。

> 假设我们已经通过 `Dinic` 求出了最大流，此时残量网络中源点和汇点必然不可达，因此可以把所有节点划分成：源点在最终残量网络中可达的点和不可达的点。把这个割记作 $(X,Y)$。接下来研究两个集合之间的原始边。
>
> 1. 从 $X$ 指向 $Y$ 的原始边：假设存在一条原始边 $u\to v$，其中 $u\in X,v\in Y$，如果这条边没有满流，我们一定可以通过这条边从 $X$ 到 $Y$，但这与汇点不可达矛盾。因此这些边一定已经全部满流。即 ${f(u,v)=c(u,v)}$。
> 2. 从 $Y$ 指向 $X$ 的原始边：假设存在一条原始边 $v\to u$，其中 $v\in Y,u\in X$。如果这条边的实际流量大于 0，那么它对应的反向残量边 $u\to v$ 的容量也大于 0。这就意味着我们能够从 $X$ 到达 $Y$，同样矛盾。因此 ${f(v,u)=0}$。

结合两个结论，$|f|=F(X,Y)-F(Y,X)$，$\begin{aligned}F(X,Y)&=C(X,Y)\\F(Y,X)&=0\end{aligned}$，代入得 $\boxed{|f|=C(X,Y)}$。

我们已经找到了一个容量恰好等于最大流的割，而任意割的容量都不能小于最大流，所以这个割必然是最小割。

### 代码实现

判定最小割边的条件是起点可达、终点不可达，整个过程可以分为三步：

1. 使用 `Dinic` 求最大流。
2. 在最终残量网络中从源点进行 DFS 或 BFS，标记可达节点。
3. 枚举原始边（所有偶数编号的边），找到所有从可达节点指向不可达节点的边。

对于上面的 `Dinic` 模板，最后一次 BFS 一定无法到达汇点，并且已经搜索完所有从源点可达的节点。因此可以用最后的 `dep` 数组来判定两个集合。

```c++
vector<int> cut;

for (int id = 0; id < (int) e.size(); id += 2)
{
    int u = e[id ^ 1].to, v = e[id].to;

    if (dep[u] != -1 && dep[v] == -1)
        cut.emplace_back(id);
}
```

如果要 DFS，写法如下：

```c++
vector<bool> vis(n + 1); // vis[u] == true -> 节点属于集合 X
auto dfs = [&](auto &&self, int u) -> void
{
    vis[u] = true;

    for (auto id: g[u])
    {
        int v = e[id].to;

        if (vis[v] || e[id].cap == 0)
            continue;

        self(self, v);
    }
};

dfs(dfs, s);

vector<int> cut;
ll sum = 0;

for (int id = 0; id < (int) e.size(); id += 2)
{
    int u = e[id ^ 1].to, v = e[id].to;

    if (vis[u] && !vis[v])
    {
        cut.emplace_back(id);
        sum += e[id].cap + e[id ^ 1].cap;
    }
}
```

求最小割的时间复杂度由 `Dinic` 决定，时间复杂度 $O(n^2m)$。

# 网络流建模

网络流建模关注的是：如何将原问题中的选择、限制和冲突关系，转化为网络流中的顶点、边和容量。

基本思想是：**用容量表示资源的使用次数限制，用边表示合法的选择关系，用流量表示实际作出的选择**。

## 二分图匹配

### 基本概念

我们把一张二分图形式化地描述为 $G=(L,R,E)$，其中 $L$ 为左部点集，$R$ 为右部点集，$E$ 为连接左右部点的边集。

从 $E$ 中选出一些边，组成集合 $M$，使得任意两条被选中的边都没有公共端点，那么称 $M$ 为该二分图的一个**匹配**。显然，每个顶点至多参与一次匹配。

| 概念     | 含义                                   |
| -------- | -------------------------------------- |
| 匹配     | 任意两条选中的边没有公共端点           |
| 匹配数   | 当前匹配包含的边数                     |
| 极大匹配 | 无法在保留现有匹配边的情况下继续添加边 |
| 最大匹配 | 匹配数最大的匹配                       |
| 完美匹配 | 所有顶点都恰好参与一次匹配             |

注意，**极大匹配不一定是最大匹配**。通常所说的二分图匹配问题，是指求解二分图的最大匹配。

### 建模思路

二分图匹配需要具备一种反悔能力。我们可以联想到网络流中的反向边。

二分图匹配的建模方式是：**建立一个超级源点 $S$ 和超级汇点 $T$，然后将 $S$ 连到左部所有点上，$T$ 连到右部所有点上，原来的边不变。把所有边的流量置为 $1$，然后从 $S$ 到 $T$ 直接跑 `Dinic` 即可**。

**这样建图的含义是：左半部的点可以向外最多提供 $1$ 单位的流量，右部点最多可以接受 $1$ 单位的流量**。这其实就是左半部分的点和右半部分的点最多参与一次匹配。对于横跨两部分的边，如果这条边上的流量为 $1$，说明选择了这对匹配关系。网络流中的反向边，代表撤销当前这个匹配，重新分配两个端点的匹配对象。

若需输出方案，在最后的残量网络上遍历左部点的邻接表即可。

一对多：如果左半部的点可以一对多进行匹配，我们只需要修改右部点到汇点之间的容量。

多对多：如果可以多对多匹配，形式化地，设每个左部点最多参与 $a_i$ 次匹配，每个右部点最多参与 $b_j$ 次匹配，每对左右部点至多匹配一次。建图方式为 $\begin{aligned}c(S,L_i)&=a_i\\c(L_i,R_j)&=1\\c(R_j,T)&=b_j\end{aligned}$。

### 衍生问题

#### 最小点覆盖

对于一个无向图 $G=(V,E)$，选择一个顶点集合 $C\subseteq V$，使得图中每条边都至少有一个端点属于 $C$，则称 $C$ 为一个**点覆盖（Vertex Cover）**。最小点覆盖问题就是要求选择尽可能少的顶点，覆盖图中的所有边。
