# 项目中用的所有函数
# __all__ 指定from ... import * ... 可以导入哪些功能（权限控制）
__all__ = ["PI","func_a","func_b","func_c"]
PI = 3.1415926
NAME = "WHl-AI-PROJECT"

def func_a():
    print("--------func_a-----------")
def func_b():
    print("--------func_b-----------")
def func_c():
    print("--------func_c-----------")

# 测试
# func_a()
# print(__name__)
# __name__:Python内置变量，表示当前模块的名字（直接运行当前模块，值为__main__；作为导入模块时，值为模块名）
if __name__ == "__main__":
    func_a()

















