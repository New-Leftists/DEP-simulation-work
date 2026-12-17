"""检验陈元懿《民主计划经济的可行性、稳定性与制度边界》式 (3)、(10)–(11)、(28)。
原文 https://zhuanlan.zhihu.com/p/2116118879420281512
这里是两个构造算例，未使用澳大利亚原始数据。只需 Python 3 标准库。
"""
from fractions import Fraction as F

def check_iteration(n):
    """A 的对角元为 0.46，第一条上副对角线为 0.45，其余为 0。
    A 为上三角阵，谱半径恒为 0.46。直接劳动向量取 1^T (I-A)，
    因而精确解 v* 为全 1 向量。使用有理数迭代，检查无穷范数下的误差。
    """
    a, b = F(46, 100), F(45, 100)
    labor = [1-a] + [1-a-b] * (n-1)
    v = labor.copy()  # 式 (3) 的 k=0
    first_error = max(abs(1-x) for x in v)
    threshold = F(1, 10**10)
    first_k = None
    after_30 = None
    for k in range(501):
        error = max(abs(1-x) for x in v) / first_error
        if k == 30:
            after_30 = error
        if first_k is None and error <= threshold:
            first_k = k
        if first_k is not None and after_30 is not None:
            return float(after_30), first_k
        v = [labor[j] + a*x + (b*v[j-1] if j else 0) for j, x in enumerate(v)]
    raise RuntimeError("500 轮内未达标")

def check_investment():
    """假定等量产能、相同上限，其他部门对二者相对权重没有影响。"""
    capacity = [100, 100]
    demand = [81, 120]
    ceiling = F(4, 5)
    utilization = [min(F(d, c), ceiling) for d, c in zip(demand, capacity)]
    gaps = [d - c*u for d, c, u in zip(demand, capacity, utilization)]
    scores = [u**3 + F(1, 20) for u in utilization]
    shares = [s / sum(scores) for s in scores]
    return list(map(float, gaps)), list(map(float, shares))

if __name__ == "__main__":
    print("规模  第30步误差相对初始误差  首次达到1e-10的步数")
    for n in (2, 4, 8, 16):
        error, k = check_iteration(n)
        print(f"{n:4d}  {error:18.9g}  {k:7d}")
    gaps, shares = check_investment()
    print("两部门需求缺口", gaps, "投资份额", shares)
