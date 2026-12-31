'''本机与已注册执行宿主的名称。'''
from __future__ import annotations
lazy from .选择 import 本机, 允许主机, 主机不允许错误

__all__=['执行宿主别名']


class 执行宿主别名:
    '把主机项翻成模型看得到的名字，并把名字解析回主机项'

    def __init__(自身,注册表:object,本机别名:str):
        '记下注册表与本机名'
        自身.注册表=注册表
        自身.本机别名=本机别名

    def 展示(自身,主机:object)->str:
        '一台机器在模型上下文里的写法'
        if 主机.种类=='local':
            return 自身.本机别名
        return 主机.标识

    def 名称表(自身,主机列表:tuple)->str:
        '把一组机器写成引号分隔的名字'
        return ', '.join('"'+自身.展示(项)+'"' for 项 in 主机列表)

    def 可用(自身,主机列表:tuple)->list:
        '列表里确实已注册的那些执行宿主名'
        结果=[]
        for 项 in 主机列表:
            if 项.种类=='local':
                结果.append(自身.本机别名)
            elif 自身.注册表.获取(项.标识) is not None:
                结果.append(项.标识)
        return 结果

    def 解析(自身,名字:str,会话:object,选择:object)->object:
        '把模型给的名字解析成主机项。不在允许列表里就拒绝'
        允许列表=选择.允许(会话)
        if 名字==自身.本机别名:
            目标=本机()
            if not any(项.种类=='local' for 项 in 允许列表):
                raise 主机不允许错误(
                    '本会话的工具调用不能在本机运行。允许的主机：'+自身.名称表(允许列表),
                )
            return 目标
        for 项 in 允许列表:
            if 项.种类=='exec-host' and 项.标识==名字:
                return 项
        raise 主机不允许错误('未知主机 "'+名字+'"；允许的主机：'+自身.名称表(允许列表))
