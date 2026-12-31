'跑模组的 register，并按加载顺序选出钩子'
from __future__ import annotations
lazy import os,re
lazy from .值 import 值工具
lazy from .匹配器 import 引擎事件,匹配器工具

__all__=['钩子注册表','创建on','登记模组']

插件名规则=re.compile(r'^[A-Za-z0-9_-]{1,64}$')#字母、数字、_ 和 -

class 钩子注册表:
    '按加载顺序放模组，钩子再按注册顺序排在模组后面'
    def __init__(自身):
        '空表'
        自身.钩子=[]
        自身.模组=[]

    def 列出(自身)->list:
        '加载顺序上的模组'
        return list(自身.模组)

    def 添加(自身,模组:dict,钩子:list):
        '放入一个模组。同名必须先卸掉'
        for 在册模组 in 自身.模组:
            if 在册模组['name']==模组['name']:
                raise RuntimeError('钩子模块 '+模组['name']+' 没加载：已有同名插件先加载')
        自身.模组.append(模组)
        自身.钩子.extend(钩子)

    def 移除(自身,名字:str):
        '卸掉一个模组和它的钩子'
        下标=-1
        序号=0
        while 序号<len(自身.模组):
            if 自身.模组[序号]['name']==名字:
                下标=序号
                break
            序号+=1
        if 下标<0:
            return
        模组=自身.模组.pop(下标)
        倒序=len(自身.钩子)-1
        while 倒序>=0:
            if 自身.钩子[倒序]['mod'] is 模组:
                自身.钩子.pop(倒序)
            倒序-=1

    def 选择(自身,事件:str,引发者:dict|None=None)->list:
        '图案选中这个事件的钩子，外层在前。模组自己的 $ 只让更早加载的模组看见'
        选中=[]
        for 钩子 in 自身.钩子:
            if 引发者 is not None and 钩子['mod']['order']>=引发者['order']:
                continue
            if 匹配器工具.事件命中(钩子['event'],事件):
                选中.append(钩子)
        选中.sort(key=lambda 钩子:钩子['mod']['order'])
        return 选中

    def 未服务(自身,模组:dict,会引发的事件:frozenset)->list:
        '这个模组按精确名挂上、但宿主从不引发的引擎事件'
        名字=[]
        for 钩子 in 自身.钩子:
            事件=钩子['event']
            if 钩子['mod'] is not 模组 or 事件 not in 引擎事件 or 事件 in 会引发的事件 or 事件 in 名字:
                continue
            名字.append(事件)
        return 名字

    def 描述(自身,模组:dict)->str:
        'claude plugin validate 那种 hooks 行'
        段=[]
        for 钩子 in 自身.钩子:
            if 钩子['mod'] is 模组:
                段.append(钩子['event']+匹配器工具.描述匹配器(钩子['matcher']))
        return ', '.join(段)

def 是匹配器(值:object)->bool:
    '匹配器必须是对象，不能是列表'
    return isinstance(值,dict)

def 创建on(模组:dict)->dict:
    '做出 register 收到的 on，并收集它登记的钩子'
    钩子=[]
    无匹配=set()#同一事件不带匹配器只能登记一次
    def on(事件:object,匹配器或钩子:object,也许钩子:object=None)->object:
        'on(事件, 钩子) 或 on(事件, 匹配器, 钩子)。返回带 catch 的登记'
        if not isinstance(事件,str):
            raise TypeError(模组['name']+'：传给 on() 的事件名不是字符串')
        if not 匹配器工具.是事件图案(事件):
            raise RuntimeError(模组['name']+'："'+事件+'" 不是事件')
        钩子函数=匹配器或钩子 if 也许钩子 is None else 也许钩子#函数在最后
        匹配器=None if 也许钩子 is None else 匹配器或钩子#有第三参才是匹配器
        if not callable(钩子函数):
            raise TypeError(模组['name']+'：on("'+事件+'") 需要钩子函数')
        if 匹配器 is not None and not 是匹配器(匹配器):
            raise TypeError(模组['name']+'：on("'+事件+'") 的匹配器必须是对象')
        if 匹配器 is None:
            if 事件 in 无匹配:
                raise RuntimeError(模组['name']+'：on("'+事件+'") 不带匹配器注册了两次')
            无匹配.add(事件)
        钩子登记={'mod':模组,'event':事件,'matcher':匹配器,'hook':钩子函数,'catchHandler':None,'reported':set()}
        钩子.append(钩子登记)
        def catch(处理函数:object):
            '挂上这条钩子的失败处理'
            if not callable(处理函数):
                raise TypeError(模组['name']+'：on("'+事件+'").catch 需要处理函数')
            钩子登记['catchHandler']=处理函数
        登记=type('登记',(),{})()#带 catch 方法的对象
        登记.catch=catch
        return 登记
    return {'on':on,'hooks':钩子}

def 登记模组(定义:dict,顺序:int)->dict:
    '跑 register。抛错时用钩子模块没加载的文案包起来'
    名字=定义['name']
    if 插件名规则.fullmatch(名字) is None:
        raise RuntimeError('模组 "'+名字+'" 没加载：插件名只能用字母、数字、_ 和 -')
    根=定义['root'] if 'root' in 定义 and 定义['root'] is not None else os.getcwd()#没给就用进程当前目录
    选项=定义['options'] if 'options' in 定义 and 定义['options'] is not None else {}
    模组={
        'name':名字,
        'version':定义['version'] if 'version' in 定义 else None,
        'root':根,#$.plugin.root
        'options':值工具.浅冻结副本(dict(选项)),
        'order':顺序,
    }
    做出=创建on(模组)
    try:
        定义['register'](做出['on'],模组['options'])
    except Exception as 错误:
        raise RuntimeError(名字+'：钩子模块没加载：register 抛出了 '+值工具.消息(错误)) from 错误
    return {'mod':模组,'hooks':做出['hooks']}
