# Python面向对象

# 创造一个数据类型（类）
class Car():

    # 类属性
    wheel = 4

    # 构造函数
    # self 相当于 java 里的 this
    def __init__(self, color, name, price):
        self.color = color
        self.name = name
        self.price = price
    def running(self):
        print(f"{self.name} car running")

    def cost(self, discount):
        """
        计算车辆最终的价格
        :param discount: 折扣
        :return: 最终价格
        """
        print(f"{self.name} car cost {self.price * discount}")

#     魔法方法
    def __str__(self):
        # print(f"{self.name} --- {self.price} --- {self.color}")
        return f"{self.name} --- {self.price} --- {self.color}"
    def __eq__(self, other):
        return self.price == other.price and self.color == other.color and self.name == other.name

    # less than
    def __lt__(self, other):
        return self.price < other.price

c1 = Car("Black", "Ford", 20000)
print(c1)
print(c1.__dict__)
c1.running()
c1.cost(0.9)
c2 = Car("Black", "Ford", 10000)
print(c2.__dict__)
# l1 = list([1, 2, 3, 4, 5])


print(c1 == c2)
print(c1 > c2)


# 类属性

print(c1.name)
print(Car.wheel)






