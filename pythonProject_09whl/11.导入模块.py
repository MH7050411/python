# 1. 导入模块 import --- 调用方式 模块名.功能名 / 别名.功能名
import random as rd
import os
import sys
import json

# 2. 导入模块中特定的某个功能 --- from ... import ...
from random import randint # 导入模块中特定的
# from random import randint as rdint# 导入模块中特定的某个功能
from random import * # 导入模块中所有的功能

# a = random.randint(1,100)
# a = rd.randint(1,100)
a = randint(1,100)
# a = rdint(1,100)
print(a)











