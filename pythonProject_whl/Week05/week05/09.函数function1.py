## 函数 function   (实现特定方法的一个黑盒子)
# 函数定义一定要在调用前，先定义后调用
from doctest import debug


# 定义
def out_line():
    print("____________")
    print("============")
# 调用 function call (callable)
out_line()


debug_mode = False

# num = 100
def circle_area_len(r):
    """
    计算圆的面积和周长
    :param r: 半径
    :return: 面积，周长
    """
    # num = 10000
    # num = 10000

    ## 作用（域使用 global 来在函数内部的局部作用域使用全局变量）
    global debug_mode
    debug_mode = True
    # print(f"num = {num}")
    area = 3.14 * r ** 2
    length = 2 * 3.14 * r
    return area , length

result = circle_area_len(5)
# print(num)
a, l = circle_area_len(5)
print(result)
print(type(result)) # <class 'tuple'>
print(a)
print(l)
print(help(circle_area_len))



# 函数的嵌套调用
def func_a():
    print("---------before a----------")
    func_b()
    print("---------after a---------")

def func_b():
    print("---------before b----------")
    func_c()
    print("---------after b----------")

def func_c():
    if debug_mode:
        print("debug info")
    print("---------c----------")

func_c()












