# # 文件操作
# # 读文件
# # 1. 打开文件
# f = open("resource/望庐山瀑布.txt", "r", encoding="utf-8")
# # 2. 读取文件中的内容
# # content = f.read() # 读取所有文件内容
# # print(content)
# content_list = f.readlines()
# print(content_list)
# for line in content_list:
#     print(line.split())
# # 3. 关闭文件
# f.close()
#
# # --------------------------写文件-----------------------------
# # 1. 打开文件
# # f = open("resource/example.txt", "w", encoding="utf-8")
# f = open("resource/example.txt", "a", encoding="utf-8")
# # 2. 写入内容
# f.write("hello world\n")
# # 3. 关闭文件
# f.close()




# # ----------------------------释放资源 方式1---------------------------------
# # 1. 打开文件
# # f = open("resource/example.txt", "w", encoding="utf-8")
# f = open("resource/example.txt", "a", encoding="utf-8")
# # 2. 写入内容
# try: # 无论try中代码以何种方式结束，finally语句中的内容都会执行
#     f.write("hello world\n")
#     print(1/0)
# # 3. 关闭文件
# finally:
#     print("关闭文件")
#     f.close()

# ----------------------------释放资源 方式2(推荐)---------------------------------
# with
# 1. 打开文件
with open("resource/example.txt", "w", encoding="utf-8") as f:
    # 2. 写文件
    f.write("hello world\n")





