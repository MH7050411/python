import json

# 构造一个JSON数据

user = {
    "name" : "张三",
    "age" : 22,
    "gender" : "male",
    "hobbies" : ["reading", "swimming"]
}

# 向磁盘当中写入JSON
with open("resource/user.json","w",encoding="utf-8") as file:
    json.dump(user, file, ensure_ascii=False, indent=4)


# 从磁盘中读取JSON数据
with open("resource/user.json","r",encoding="utf-8") as file:
    user_from_disk = json.load(file)
    print(user_from_disk)
    print(type(user_from_disk)) # <class 'dict'>


# import datetime
# print(datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))







