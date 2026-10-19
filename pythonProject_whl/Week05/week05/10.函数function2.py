## Python的函数参数
def stu_info(name, age, gender, city="北京"):  # 默认参数要放在形参的最后位置
    print(f"姓名：{name} 年龄：{age} 性别：{gender} 城市：{city}")
    return {"name":name, "age":age, "gender":gender, "city":city}

# 1. 位置参数（按照形参的位置依次去传递参数）
stu_dict = stu_info("张三", 18, "男", "北京")

# 2. 关键字参数（按照形参的名称，以键值对的方式赋值）
stu_dict1 = stu_info(city="北京", name="张三", age=18, gender="男")
print(stu_dict1)
# 2.2 位置参数和关键字参数混合传递 (位置参数在前，关键字参数在后)
stu_dict1_1 = stu_info("张三", 18, gender="男", city="北京")
print(stu_dict1_1)


# 3. 默认参数（函数定义时给形参赋值的默认值）
# 默认参数如果有，一定要放在形参列表后面
stu_dict2 = stu_info("张三", 18, "男")
stu_dict3 = stu_info("张三", 18, "男", "tianjin")
print(stu_dict2)
print(stu_dict3)


# 4. 不定长参数 --- *args --- 将传入的一批数据封装到 args 这个 tuple 当中
def calc_data(*args):
    """
    根据传进来的数据，计算这批数据的平均值
    :param args: 需要计算的一批数据
    :return: 这批数据的平均值
    """
    # print(args)
    # print(type(args)) # <class 'tuple'>
    # for i in arg
    avg_value = sum(args) / len(args)
    return avg_value


calc_data(1, 2, 3, 4, 5)
print(calc_data(1, 2, 3, 4, 5, 6, 7, 8, 9))

# 5. 不定长参数 --- **kwargs --- 将你传入的若干键值对选项封装到 kwargs 这个字典当中
def calc_data_kw(*args, **kwargs):
    """
    根据传入的这批数据，计算数据的平均值，将平均值保留两位小数
    :param args: 传入的一批数据
    :param kwargs: round-保留小数的位数；print-是否打印
    :return: 这批数据的平均值·
    """
    # round()
    if kwargs.get('round') is not None:
        avg_value = round(sum(args)) / len(args), kwargs.get("round")
    else:
        avg_value = sum(args) / len(args)

    if kwargs.get('print'):
        print(avg_value)

    return avg_value

v = calc_data_kw(1, 13, 2, 34, 45, round = 2, print = True, name = "张三")


## 形参的顺序问题
## 位置参数 --> 默认参数 --> *args --> 关键字参数 --> **kwargs
def func(a, b = 0, *args, city, **kwargs):
    print(a, b, args, city, kwargs)

func(1, 2, 3, 4, 5, "tianjin", city="北京", lang = "python", name="zhangsan")



# 函数的参数可以是函数类型，函数名也是一种变量类型，可以赋值操作 op = add
def add(a, b):
    return a + b
op = add
print(op(1, 2))

def calc(a, b, operator):
    return operator(a, b)
print(calc(1, 2, add))










