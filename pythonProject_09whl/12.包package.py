# 如何使用包
# 导入包中的模块
# import moduel_package.my_func
# from moduel_package import my_var
import moduel_package
from moduel_package import *

# moduel_package.my_func.func_a()
my_func.func_a()
print(my_var.PI)

import moduel_package
print(moduel_package.__email__)
print(moduel_package.__version__)
print(moduel_package.__author__)

import streamlit as st
# 安装第三方包
# pip install 包名(streamlit)
# pip list
