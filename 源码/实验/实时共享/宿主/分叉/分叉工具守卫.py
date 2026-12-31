'分叉孩子自己的工具守卫。拒绝是单调的，后面的层不能再改成允许'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from .分叉上限 import 上限请求,分叉工具决定
lazy from .分叉策略 import 分叉决定
__all__=['守卫请求','守卫端口','守卫安装','当前守卫安装','孩子执行输入','执行端口','决定分叉工具','分叉工具守卫','安装孩子执行']

@数据类(frozen=True)
class 守卫请求:
    '守卫看的孩子、工具、路径和可选令牌'
    孩子会话号:str
    工具名:str
    路径表:object
    无文件副作用:bool
    令牌:object=None

@数据类(frozen=True)
class 守卫端口:
    '工具守卫问宿主的四个入口'
    归属孩子:object
    上限已装:object
    工具可信:object
    授权读路径:object

@数据类(frozen=True)
class 守卫安装:
    '已经挂上的守卫和它的拆除'
    守卫函数:object
    拆除:object

@数据类(frozen=True)
class 当前守卫安装:
    '孩子上下文上当前那次安装。后来的安装换掉这一份'
    当前安装:object=None

@数据类(frozen=True)
class 孩子执行输入:
    '装上孩子执行时交进去的标识、上限、守卫和判定'
    孩子会话号:str
    上限:object
    守卫:object
    判定源:object

@数据类(frozen=True)
class 执行端口:
    '登记守卫和判定、记下上限的宿主入口'
    取上下文:object
    登记守卫:object
    登记判定源:object
    记下上限:object
    放开上限:object

def 决定分叉工具(上限:object,请求:守卫请求,端口:守卫端口)->object:
    '先看上限，再看是不是宿主自己装的工具，最后逐条路径要有授权'
    决定=分叉工具决定(上限,上限请求(请求.孩子会话号,请求.孩子会话号,请求.工具名))
    if not 决定.允许:
        return 决定
    if not 端口.工具可信(请求.孩子会话号,请求.工具名):
        return 分叉决定(False,'fork-tool-not-permitted','分叉不能使用 '+请求.工具名+'，此宿主没有安装它')
    if 请求.路径表 is None:
        return 分叉决定(False,'fork-paths-unknown','分叉不能运行路径无法确定的工具')
    if len(请求.路径表)==0 and not 请求.无文件副作用:
        return 分叉决定(False,'fork-paths-unknown','分叉不能运行文件系统效果无法确定的工具')
    for 路径 in 请求.路径表:
        if not 端口.授权读路径(请求.孩子会话号,路径,请求.令牌):
            return 分叉决定(False,'fork-path-outside-workspace','分叉只能读取获准工作区里的内容')
    return 分叉决定(True)

def 分叉工具守卫(端口:守卫端口,取上限:可调用,描述:可调用)->可调用:
    '登记到孩子自己的工具运行时。归不上孩子就拒绝'
    def 守卫(执行:object)->str|None:
        '返回拒绝原因。允许时没有原因'
        孩子=端口.归属孩子(执行)
        if 孩子 is None:
            return '分叉没有子会话就不能行动'
        if not 端口.上限已装(孩子):
            return '没有为这个分叉安装只读执行限制'
        事实=描述(执行)
        请求=守卫请求(孩子,执行.工具名,事实.路径表,事实.无文件副作用,执行.令牌)
        决定=决定分叉工具(取上限(孩子),请求,端口)
        if 决定.允许:
            return None
        return 决定.说明
    return 守卫

def 安装孩子执行(输入:孩子执行输入,端口:执行端口)->可调用|None:
    '两条运行时登记都成功之后才记下上限。旧安装的判定不再留着'
    #没有孩子上下文就装不上。旧安装先拆掉
    上下文=端口.取上下文(输入.孩子会话号)
    if 上下文 is None:
        return None
    所有者=上下文.__dict__.get('liveshareForkToolGuard')
    if 所有者 is not None and 所有者.当前安装 is not None:
        所有者.当前安装.拆除()

    #判定源和持久守卫。任一失败就停
    拆判定=端口.登记判定源(上下文,输入.判定源)
    if 拆判定 is None:
        return None
    if 所有者 is None:
        新建=当前守卫安装()
        def 持久守卫(执行:object)->str|None:
            '还没公布安装时一律拒绝'
            安装=新建.当前安装
            if 安装 is None:
                return '没有为这个分叉安装只读执行限制'
            return 安装.守卫函数(执行)
        if 端口.登记守卫(上下文,持久守卫) is None:
            拆判定()
            return None
        上下文.__dict__['liveshareForkToolGuard']=新建
        所有者=新建

    #两条都成了才记下上限，并交回拆除器
    if not 端口.记下上限(输入.孩子会话号,输入.上限):
        拆判定()
        return None
    持有=所有者
    安装=None
    def 拆除():
        '后任已经换上时，旧拆除器什么也不做'
        if 持有.当前安装 is not 安装:
            return
        object.__setattr__(持有,'当前安装',None)#冻结记录按身份认这一次安装
        拆判定()
        端口.放开上限(输入.孩子会话号)
    安装=守卫安装(输入.守卫,拆除)
    object.__setattr__(持有,'当前安装',安装)
    return 拆除
