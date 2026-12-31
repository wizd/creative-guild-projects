// 双层 PCB 网格布线器（PathFinder 协商拥塞算法）。
//
// 用法：router <in.txt> <out.txt>，两个文件由 gen_pcb.py 写出 / 读入，单位 mm。
//   输入  NET id 半线宽 | PAD net 层掩码 x0 y0 x1 y1 | SEG net 层 x1 y1 x2 y2 半宽 | VIA net x y | HOLE x y r | KEEP 层掩码 x0 y0 x1 y1
//   输出  SEG net 层 x1 y1 x2 y2 半宽 | VIA net x y
// 思路：每条网先各走最短路，允许相互冲突；随后逐轮抬高冲突处的代价并重布冲突的网，直到没有冲突。
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <sstream>
#include <vector>

constexpr double G = 0.1, SIZE = 50.0;
constexpr int W = int(SIZE / G) + 1, CELLS = W * W;
constexpr double CLR = 0.145;                     // 规则 0.13，余量补偿斜线中点误差
constexpr double VIA_R = 0.3, HOLE_R = 0.15, HOLE_CLR = 0.2, HOLE2HOLE = 0.25, PAD_VIA = 0.08;
constexpr double CLASS_R[3] = {0.075, 0.15, VIA_R};  // 信号线、电源线、过孔
constexpr int VIA_CLASS = 2;

struct Item { int net, layers; double x1, y1, x2, y2, r; bool rect; };  // rect：矩形；否则为半径 r 的线段
struct Path { std::vector<int> nodes; };                                  // node = layer * CELLS + y * W + x

static double dist(const Item &it, double x, double y) {
  if (it.rect) {
    double dx = std::max({it.x1 - x, 0.0, x - it.x2}), dy = std::max({it.y1 - y, 0.0, y - it.y2});
    if (dx == 0 && dy == 0) return -std::min({x - it.x1, it.x2 - x, y - it.y1, it.y2 - y});
    return std::hypot(dx, dy);
  }
  double vx = it.x2 - it.x1, vy = it.y2 - it.y1, l2 = vx * vx + vy * vy;
  double t = l2 ? std::clamp(((x - it.x1) * vx + (y - it.y1) * vy) / l2, 0.0, 1.0) : 0;
  return std::hypot(x - it.x1 - t * vx, y - it.y1 - t * vy) - it.r;
}

template <class F> static void cellsNear(const Item &it, double d, F f) {
  double m = d + it.r + G;
  int x0 = std::max(0, int((std::min(it.x1, it.x2) - m) / G)), x1 = std::min(W - 1, int((std::max(it.x1, it.x2) + m) / G) + 1);
  int y0 = std::max(0, int((std::min(it.y1, it.y2) - m) / G)), y1 = std::min(W - 1, int((std::max(it.y1, it.y2) + m) / G) + 1);
  for (int y = y0; y <= y1; y++)
    for (int x = x0; x <= x1; x++)
      if (dist(it, x * G, y * G) < d) f(y * W + x);
}

constexpr int FREE = -1, BLOCKED = -2;
static std::vector<int> owner[3][2];             // 固定铜皮：该类走线中心可否落在此格
static std::vector<uint16_t> use[3][2];          // 已布网络占用计数
static std::vector<float> hist[2];
static std::vector<char> noVia;                  // 焊盘内、孔附近

static void claim(int &o, int net) { o = o == FREE || o == net ? net : BLOCKED; }

int main(int argc, char **argv) {
  if (argc < 3) return 2;
  for (auto &c : owner) for (auto &l : c) l.assign(CELLS, FREE);
  for (auto &c : use) for (auto &l : c) l.assign(CELLS, 0);
  for (auto &l : hist) l.assign(CELLS, 0);
  noVia.assign(CELLS, 0);

  std::map<int, int> netClass;
  std::map<int, std::vector<Item>> items;
  std::ifstream in(argv[1]);
  std::string line, k;
  int anon = 1000000;
  auto obstacle = [&](const Item &it, double extra = CLR) {
    for (int c = 0; c < 3; c++)
      for (int l = 0; l < 2; l++)
        if (it.layers >> l & 1) cellsNear(it, CLASS_R[c] + extra, [&](int i) { claim(owner[c][l][i], it.net); });
  };
  auto hole = [&](double x, double y, double r) {
    cellsNear({0, 3, x, y, x, y, r, false}, HOLE2HOLE + HOLE_R, [&](int i) { noVia[i] = 1; });
  };
  while (std::getline(in, line)) {
    std::istringstream s(line);
    s >> k;
    if (k == "NET") {
      int id; double hw; s >> id >> hw;
      netClass[id] = hw > 0.1 ? 1 : 0;
    } else if (k == "PAD") {
      Item it{0, 0, 0, 0, 0, 0, 0, true};
      s >> it.net >> it.layers >> it.x1 >> it.y1 >> it.x2 >> it.y2;
      if (it.net <= 0) it.net = anon++;
      obstacle(it);
      cellsNear(it, VIA_R + PAD_VIA, [&](int i) { noVia[i] = 1; });
      items[it.net].push_back(it);
    } else if (k == "SEG") {
      Item it{0, 0, 0, 0, 0, 0, 0, false};
      int layer; s >> it.net >> layer >> it.x1 >> it.y1 >> it.x2 >> it.y2 >> it.r;
      it.layers = 1 << layer;
      obstacle(it);
      items[it.net].push_back(it);
    } else if (k == "VIA") {
      Item it{0, 3, 0, 0, 0, 0, VIA_R, false};
      s >> it.net >> it.x1 >> it.y1;
      it.x2 = it.x1, it.y2 = it.y1;
      obstacle(it);
      hole(it.x1, it.y1, HOLE_R);
      items[it.net].push_back(it);
    } else if (k == "HOLE") {
      double x, y, r; s >> x >> y >> r;
      obstacle({anon++, 3, x, y, x, y, r, false}, HOLE_CLR);
      hole(x, y, r);
    } else if (k == "KEEP") {
      Item it{anon++, 3, 0, 0, 0, 0, 0, true};
      s >> it.layers >> it.x1 >> it.y1 >> it.x2 >> it.y2;
      obstacle(it, 0.01);
    }
  }

  // 每条网的端子：同网固定铜皮按重叠关系合并成簇
  struct Net { int id, cls; std::vector<std::vector<int>> clusters; std::vector<Path> paths; std::vector<int> stamps[3][2]; };
  std::vector<Net> nets;
  for (auto &[id, cls] : netClass) {
    auto &v = items[id];
    std::vector<int> parent(v.size());
    for (size_t i = 0; i < v.size(); i++) parent[i] = i;
    auto root = [&](int i) { while (parent[i] != i) i = parent[i]; return i; };
    std::map<int, int> first;
    std::vector<std::vector<int>> cells(v.size());
    for (size_t i = 0; i < v.size(); i++) {
      // 矩形焊盘取内接胶囊形，保证端点落在圆角 / 椭圆焊盘的铜皮内
      Item t = v[i];
      if (t.rect) {
        double w = t.x2 - t.x1, h = t.y2 - t.y1, r = std::min(w, h) / 2;
        t = {t.net, t.layers, t.x1 + r, t.y1 + r, t.x2 - r, t.y2 - r, r - 0.03, false};
      }
      for (int l = 0; l < 2; l++)
        if (t.layers >> l & 1) cellsNear(t, -0.02, [&](int c) {
          int n = l * CELLS + c;
          cells[i].push_back(n);
          auto [it, fresh] = first.emplace(n, i);
          if (!fresh) parent[root(i)] = root(it->second);
        });
      if (cells[i].empty()) { fprintf(stderr, "端子太小，网络 %d\n", id); return 1; }
    }
    std::map<int, std::vector<int>> group;
    for (size_t i = 0; i < v.size(); i++) { auto &g = group[root(i)]; g.insert(g.end(), cells[i].begin(), cells[i].end()); }
    if (group.size() < 2) continue;
    Net n{id, cls, {}, {}, {}};
    for (auto &[r, g] : group) n.clusters.push_back(g);
    nets.push_back(std::move(n));
  }
  // 端子少的先布，GND / 电源这类大网后布
  std::stable_sort(nets.begin(), nets.end(), [](const Net &a, const Net &b) { return a.clusters.size() < b.clusters.size(); });

  std::vector<float> cost(2 * CELLS);
  std::vector<int> from(2 * CELLS), mark(2 * CELLS, -1);
  int stamp = 0;
  double pres = 0.6;

  auto stampPath = [&](Net &n) {
    std::set<int> seen[3][2];
    for (auto &p : n.paths)
      for (size_t i = 0; i < p.nodes.size(); i++) {
        int a = p.nodes[i], b = p.nodes[i ? i - 1 : 0], la = a / CELLS, lb = b / CELLS, c = a % CELLS, d = b % CELLS;
        bool via = la != lb;
        Item it{n.id, via ? 3 : 1 << la, d % W * G, d / W * G, c % W * G, c / W * G, via ? VIA_R : CLASS_R[n.cls], false};
        for (int k = 0; k < 3; k++)
          for (int l = 0; l < 2; l++)
            if (it.layers >> l & 1) cellsNear(it, CLASS_R[k] + CLR, [&](int i) { seen[k][l].insert(i); });
      }
    for (int k = 0; k < 3; k++)
      for (int l = 0; l < 2; l++) {
        n.stamps[k][l].assign(seen[k][l].begin(), seen[k][l].end());
        for (int i : n.stamps[k][l]) use[k][l][i]++;
      }
  };
  auto unstamp = [&](Net &n) {
    for (int k = 0; k < 3; k++)
      for (int l = 0; l < 2; l++) { for (int i : n.stamps[k][l]) use[k][l][i]--; n.stamps[k][l].clear(); }
  };

  auto route = [&](Net &n) {
    n.paths.clear();
    std::vector<std::vector<int>> left = n.clusters;
    std::vector<int> tree = left.back();
    left.pop_back();
    std::set<int> ownVias;
    std::vector<int> goal(2 * CELLS, -1);
    while (!left.empty()) {
      std::fill(goal.begin(), goal.end(), -1);
      for (size_t i = 0; i < left.size(); i++) for (int c : left[i]) goal[c] = i;
      stamp++;
      using QE = std::pair<float, int>;
      std::priority_queue<QE, std::vector<QE>, std::greater<QE>> q;
      auto push = [&](int node, float c, int f) {
        if (mark[node] == stamp && cost[node] <= c) return;
        mark[node] = stamp, cost[node] = c, from[node] = f;
        q.push({c, node});
      };
      for (int t : tree) push(t, 0, -1);
      int hit = -1;
      while (!q.empty()) {
        auto [c, u] = q.top();
        q.pop();
        if (c > cost[u]) continue;
        if (goal[u] >= 0) { hit = u; break; }
        int l = u / CELLS, i = u % CELLS, x = i % W, y = i / W;
        auto enter = [&](int layer, int j, int cls, double len) -> float {
          int o = owner[cls][layer][j];
          if (o != FREE && o != n.id) return -1;
          double layerCost = layer == 0 && y < 300 ? 1.6 : 1.0;  // 上半部正面留给 VLED 铺铜
          return len * layerCost * (1 + hist[layer][j]) * (1 + pres * use[cls][layer][j]);
        };
        for (int dy = -1; dy <= 1; dy++)
          for (int dx = -1; dx <= 1; dx++) {
            if (!dx && !dy) continue;
            int nx = x + dx, ny = y + dy;
            if (nx < 0 || ny < 0 || nx >= W || ny >= W) continue;
            float e = enter(l, ny * W + nx, n.cls, dx && dy ? 1.4142 : 1.0);
            if (e < 0) continue;
            // 拐弯略加价，走线更直
            if (from[u] >= 0 && from[u] / CELLS == l) { int p = from[u] % CELLS; if (x - p % W != dx || y - p / W != dy) e += 0.4f; }
            push(l * CELLS + ny * W + nx, c + e, u);
          }
        if (!noVia[i]) {
          bool close = false;
          for (int v : ownVias) close |= v != i && std::hypot(v % W - x, v / W - y) * G < 2 * HOLE_R + HOLE2HOLE;
          float a = enter(0, i, VIA_CLASS, 8), b = enter(1, i, VIA_CLASS, 8);
          if (!close && a >= 0 && b >= 0) push((1 - l) * CELLS + i, c + a + b, u);
        }
      }
      if (hit < 0) {
        fprintf(stderr, "网络 %d 有 %zu 簇连不上，起点 (%.1f, %.1f)，剩余：", n.id, left.size(), tree[0] % CELLS % W * G, tree[0] % CELLS / W * G);
        for (auto &c : left) fprintf(stderr, " (%.1f, %.1f)%s", c[0] % CELLS % W * G, c[0] % CELLS / W * G, c[0] < CELLS ? "正" : "背");
        fprintf(stderr, "\n");
        return false;
      }
      Path p;
      for (int u = hit; u >= 0; u = from[u]) p.nodes.push_back(u);
      for (size_t i = 1; i < p.nodes.size(); i++)
        if (p.nodes[i] / CELLS != p.nodes[i - 1] / CELLS) ownVias.insert(p.nodes[i] % CELLS);
      int g = goal[hit];
      tree.insert(tree.end(), p.nodes.begin(), p.nodes.end());
      tree.insert(tree.end(), left[g].begin(), left[g].end());
      left.erase(left.begin() + g);
      n.paths.push_back(std::move(p));
    }
    return true;
  };

  // 路径自身占用的格子上还有别的网 = 冲突
  auto conflicts = [&](const Net &n, bool raise) {
    int k = 0;
    for (auto &p : n.paths)
      for (size_t i = 0; i < p.nodes.size(); i++) {
        int u = p.nodes[i], l = u / CELLS, c = u % CELLS;
        bool via = (i && p.nodes[i - 1] % CELLS == c) || (i + 1 < p.nodes.size() && p.nodes[i + 1] % CELLS == c);
        int cls = via ? VIA_CLASS : n.cls;
        if (use[cls][l][c] > 1) { k++; if (raise) hist[l][c] += 0.5f; }
      }
    return k;
  };

  for (int iter = 0; iter < 400; iter++) {
    int bad = 0, total = 0;
    for (auto &n : nets) {
      if (iter && !conflicts(n, false)) continue;
      unstamp(n);
      if (!route(n)) return 1;
      stampPath(n);
    }
    for (auto &n : nets) { int c = conflicts(n, true); bad += c > 0; total += c; }
    if (iter % 10 == 0 || !bad) fprintf(stderr, "第 %d 轮：%d 条网有冲突（%d 格）\n", iter + 1, bad, total);
    if (!bad) {
      std::ofstream out(argv[2]);
      for (auto &n : nets)
        for (auto &p : n.paths)
          for (size_t i = 1, s = 0; i < p.nodes.size(); i++) {
            int a = p.nodes[i - 1], b = p.nodes[i];
            if (a / CELLS != b / CELLS) { out << "VIA " << n.id << ' ' << a % CELLS % W * G << ' ' << a % CELLS / W * G << '\n'; s = i; continue; }
            bool end = i + 1 == p.nodes.size() || p.nodes[i + 1] - b != b - a;
            if (!end) continue;
            int c = p.nodes[s] % CELLS, d = b % CELLS;
            out << "SEG " << n.id << ' ' << b / CELLS << ' ' << c % W * G << ' ' << c / W * G << ' ' << d % W * G << ' ' << d / W * G << ' ' << CLASS_R[n.cls] << '\n';
            s = i;
          }
      return 0;
    }
    pres = std::min(pres * 1.15, 60.0);
  }
  fprintf(stderr, "未收敛\n");
  return 1;
}
