---
title: Good Bye 2026
published: 2027-01-02
description: "Codeforces Round Good Bye 2026"
image: "https://img.hailuo4ever.com/cover/codeforces.png"
tags: [算法题解, Codeforces]
category: "Algorithm"
draft: false
lang: ""
---

> [!NOTE]
>
> 比赛链接：[Good Bye 2026 - Codeforces](https://codeforces.com/contest/2301)

# A - Deletion Game

> 关键词：模拟

## Code

```c++
// Problem: CF 2301 A
// Contest: Codeforces - Good Bye 2026
// URL: https://codeforces.com/contest/2301/problem/A
// Time: 2026-12-29 22:35:16
#include <bits/stdc++.h>
#include <cassert>
using namespace std;

#ifdef LOCAL
#include "Debug.hpp"
#else
#define debug(...) ((void) 0)
#endif

#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define eb emplace_back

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
const int N = 201;
const ll INF = 4e18;

mt19937 rnd(chrono::steady_clock::now().time_since_epoch().count());
int rand(int l, int r)
{
    return uniform_int_distribution<int>(l, r)(rnd);
}

void solve()
{
    int n;
    cin >> n;

    vector<int> a(n + 1), vis(N);
    for (int i = 1; i <= n; i++)
        cin >> a[i];

    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= n; j++)
            if (a[i] + a[j] <= 100)
                vis[a[i] + a[j]] = true;

    int res = 0;
    for (int i = 1; i <= n; i++)
    {
        if (vis[a[i]])
            res++;
    }

    cout << res << endl;
}

int main()
{
    ios::sync_with_stdio(0), cin.tie(0);

    int T = 1;
    cin >> T;

    while (T--)
        solve();

    return 0;
}
```

# B - Eating Contest

> 关键词：博弈论

## 思路

考虑对铀蛋糕的位置分类讨论。如果它位于地图边界，那么先手直接赢，考虑他在里面的情况。我们发现，如果有一个人吃掉了铀蛋糕周围四个的任意一个蛋糕，他一定会输，因为下一个人总能吃到铀蛋糕然后赢。因此，他周围的四个蛋糕一定是只有在不得不吃的情况下才会被吃。所以判断 $n \times m - 5$ 的奇偶性即可。

## Code

```c++
// Problem: CF 2301 B
// Contest: Codeforces - Good Bye 2026
// URL: https://codeforces.com/contest/2301/problem/B
// Time: 2026-12-29 22:40:40
#include <bits/stdc++.h>
#include <cassert>
using namespace std;

#ifdef LOCAL
#include "Debug.hpp"
#else
#define debug(...) ((void) 0)
#endif

#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define eb emplace_back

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
    int n, m, x, y;
    cin >> n >> m >> x >> y;

    auto judge = [&](int x, int y) -> bool { return (x == 1 or x == n or y == 1 or y == m); };

    if (judge(x, y))
        cout << "Alice" << endl;
    else
        cout << ((n * m - 1) & 1 ? "Alice" : "Bob") << endl;
}

int main()
{
    ios::sync_with_stdio(0), cin.tie(0);

    int T = 1;
    cin >> T;

    while (T--)
        solve();

    return 0;
}
```

# C - Learning Bitwise Operations

> 关键词：贪心

## 思路

通过观察计算答案的式子我们会发现，这 $k$ 个数若想在第 $x$ 位上不产生贡献，需要他们这一位都为 $0$ 或都为 $1$。

考虑按位贪心，从最高位开始，如果这一位的答案可以是 $0$，就一定要让他是 $0$，否则这一位如果是 $1$，答案不可能更优。

这是一个可以递归求解的问题，可以从高位往下搜索，时间复杂度 $O(19n)$。

## Code

```c++
// Problem: CF 2301 C
// Contest: Codeforces - Good Bye 2026
// URL: https://codeforces.com/contest/2301/problem/C
// Time: 2026-12-29 22:53:37
#include <bits/stdc++.h>
#include <cassert>
using namespace std;

#ifdef LOCAL
#include "Debug.hpp"
#else
#define debug(...) ((void) 0)
#endif

#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define eb emplace_back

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
    int n, k;
    cin >> n >> k;

    vector<int> a(n);
    for (auto &x: a)
        cin >> x;

    auto dfs = [&](this auto &&self, const vector<int> &b, int u) -> int
    {
        if (u < 0)
            return 0;

        vector<int> u0, u1;
        for (const auto &x: b)
            (x >> u & 1) ? u1.eb(x) : u0.eb(x);

        if (u0.size() < k and u1.size() < k)
            return (1 << u) + self(b, u - 1);

        int res = inf;
        if (u0.size() >= k)
            res = min(res, self(u0, u - 1));

        if (u1.size() >= k)
            res = min(res, self(u1, u - 1));

        return res;
    };

    cout << dfs(a, 19) << endl;
}

int main()
{
    ios::sync_with_stdio(0), cin.tie(0);

    int T = 1;
    cin >> T;

    while (T--)
        solve();

    return 0;
}
```

# D - Blackboards

> 关键词：找性质，模拟，枚举

## 思路

个人觉得很难的一个推性质题。首先需要发现选择同黑板和不同黑板对最终答案的贡献差异，然后利用公共偏移量 $d$ 证明每次操作具有无后效性，然后枚举连续段来计算最终答案。

![](https://img.hailuo4ever.com/codeforces/goodbye2026_D.jpg)

## Code

```c++
// Problem: CF 2301 D
// Contest: Codeforces - Good Bye 2026
// URL: https://codeforces.com/contest/2301/problem/D
// Time: 2026-12-30 12:54:02
#include <bits/stdc++.h>
#include <cassert>
using namespace std;

#ifdef LOCAL
#include "Debug.hpp"
#else
#define debug(...) ((void) 0)
#endif

#define endl '\n'
#define all(x) (x).begin(), (x).end()
#define eb emplace_back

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

    vector<ll> a(n + 1), b(m + 1), sa(n + 1), sb(m + 1);
    for (int i = 1; i <= n; i++)
        cin >> a[i];

    for (int i = 1; i <= m; i++)
        cin >> b[i];

    sort(a.begin() + 1, a.end(), greater<ll>());
    sort(b.begin() + 1, b.end(), greater<ll>());

    for (int i = 1; i <= n; i++)
        sa[i] = sa[i - 1] + a[i];

    for (int i = 1; i <= m; i++)
        sb[i] = sb[i - 1] + b[i];

    ll res = -INF;
    for (int i = 1; i <= min(n, m + 1); i++)
    {
        for (int j = max(1, i - 1); j <= min(m, i + 1); j++)
        {
            if (i >= j) // end with A
                res = max(res, 2 * sa[i - 1] + a[i] + 2 * sb[j]);

            if (i <= j) // end with B
                res = max(res, 2 * sa[i] + 2 * sb[j] - b[j]);
        }
    }

    cout << res << endl;
}

int main()
{
    ios::sync_with_stdio(0), cin.tie(0);

    int T = 1;
    cin >> T;

    while (T--)
        solve();

    return 0;
}

```

# E - Mooclear War

> 关键词：图论