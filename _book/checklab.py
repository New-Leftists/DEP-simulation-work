"""《民主计划经济的制度设计》第三章与附录第二题。仅需 Python 3.8 或以上。
不放回、分层随机抽查。假设完整名册，独立复核完全正确，劳动群体关心期望金额。
"""
from math import comb
from fractions import Fraction as F

def distribution(size, high, n):
    """估计的真高负担班次总数及其概率，按每个组的实际大小加权。"""
    if size == 0:
        return [(0, F(1))]
    assert 1 <= n <= size
    return [(F(size*k,n), F(comb(high,k)*comb(size-high,n-k),comb(size,n)))
            for k in range(max(0,n-size+high),min(n,high)+1)]

def experiment(missed, extra, audit=10):
    """按申报分成两组。高组样本量就近取整，半数进一，每个非空组至少抽一件。"""
    assert 0<=missed<=20 and 0<=extra<=80 and 2<=audit<=100
    m = 20 - missed + extra
    n = (0 if m==0 else audit if m==100 else
         min(audit-1,m,max(1,audit-(100-m),(m*audit+50)//100)))
    h = distribution(m,20-missed,n)
    l = distribution(100-m,missed,audit-n)
    linear = award_probability = F(0)
    for x,p in h:
        for y,q in l:
            linear += 16*(x+y)*p*q
            if x+y>=30:
                award_probability += p*q
    return 16*m, linear, linear+200*award_probability

if __name__ == "__main__":
    table = {(i,j):experiment(i,j) for i in range(21) for j in range(81)}
    assert len(table)==1701 and all(row[1]==320 for row in table.values())
    assert (table[0,20][2]-320)/200 == F(27645,91390)
    for idx,rule in enumerate(["直接自报","分层线性","分层另加门槛奖"]):
        best=max(row[idx] for row in table.values())
        real=table[0,0][idx]
        winners=[k for k,v in table.items() if v[idx]==best]
        print(f"{rule}  真报 {float(real):.2f}  最高 {float(best):.2f}  增益 {float(best-real):.2f}  最优报法数 {len(winners)}")
        if len(winners)<=5:
            print("（漏报，冒报）",winners)
    assert (3,73) in winners and round(float(best),2)==383.87
