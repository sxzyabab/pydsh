'分叉孩子和共享源会话的真实约束。读替换没装上就不算约束成功'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
if 仅类型检查:
    from ....依赖.cordis import 上下文
lazy from .分叉策略 import 只读分叉上限,可写分叉上限
lazy from .分叉工具守卫 import 分叉工具守卫,安装孩子执行,守卫端口,孩子执行输入,执行端口
lazy from .共享工具 import 共享工具档案表,补上默认搜索根
lazy from ..线路json import 线路json工具
lazy from .....文件系统.文件系统 import 沙箱拒绝

__all__=['登记失败','安装失败','分叉执行目标','预检分叉孩子','安装宿主分叉执行','安装分叉执行']

@数据类(frozen=True)
class 登记失败:
    '一次工具登记没挂上'
    工具名:str
    错误:object

@数据类(frozen=True)
class 安装失败:
    '装上限时留下的登记失败。还没失败就是空'
    登记失败记录:object=None

@数据类(frozen=True)
class 分叉执行目标:
    '给一个孩子装上限时要用的宿主材料'
    孩子会话号:str
    孩子上下文:object
    孩子作用域:object
    获准根:object
    工作目录:object
    解析策略:object
    文件系统:object
    工具表:object
    分叉表:object
    描述函数:object
    可写:object=None
    已授权判定:object=None
    刷新授权:object=None

读工具='read'
写工具='write'

def 获取服务(上下文:object,名字:str)->object:
    读取服务=getattr(上下文,'get',None)
    if 读取服务 is None:
        return None
    return 读取服务(名字)

def 说明错误(错误:object)->str:
    return str(错误)

def 获取部署定义(工具表:object,上下文:object,范围:object,名字:str)->object:
    找到=None
    if 上下文 is not None and hasattr(上下文,'tools'):
        找到=上下文.tools.get(名字,范围)
    if 找到 is None and 工具表 is not None:
        找到=工具表.get(名字)
    return 找到

def 授权根拒绝(候选:object,操作:str)->object:
    展示=候选.get('displayPath') if isinstance(候选,dict) else str(候选)
    return 沙箱拒绝('不能'+操作+' "'+展示+'"：它不在这个会话获准的工作区里')

def 确认在根内(文件系统:object,工作根:object,候选:object,操作:str):
    if 文件系统.contains(工作根,候选):
        return
    raise 授权根拒绝(候选,操作)

def 预检分叉孩子(上下文:上下文,孩子会话标识:str):
    '激活之前先证明工作区能解析。没有会话查询就留给激活'
    查询=获取服务(上下文,'sessionQuery')
    文件系统=获取服务(上下文,'fs')
    观察=None if 查询 is None else getattr(查询,'observeSession',None)
    if 观察 is None or 文件系统 is None:
        return
    try:
        观察到=观察(孩子会话标识)
        会话头=观察到.会话头
        工作目录=会话头['cwd'] if 'cwd' in 会话头 else None
    except Exception as 错误:
        raise RuntimeError('分叉 '+孩子会话标识+' 预检失败：'+说明错误(错误))
    if 工作目录 is None:
        raise RuntimeError('分叉 '+孩子会话标识+' 没有可限制的工作区')
    try:
        文件系统.resolve(工作目录)
    except Exception:
        raise RuntimeError('分叉 '+孩子会话标识+' 无法限制：它的工作区无法解析')

def 安装分叉执行(目标:分叉执行目标,失败:安装失败|None=None)->可调用|None:
    '给一个孩子装上限。读替换装不上就整次放弃'
    #记下要换掉的工具和拆除器
    if 失败 is None:
        失败=安装失败()
    上下文=目标.孩子上下文
    文件系统=目标.文件系统
    分叉=目标.分叉表
    担保工具=set()
    直通={}
    拆除器=[]

    def 部署(名字:str)->object:
        return 获取部署定义(目标.工具表,上下文,目标.孩子作用域,名字)

    def 要求仍许可(工具名:str):
        if not 分叉.执行已装(目标.孩子会话号) or (目标.已授权判定 is not None and 目标.已授权判定(工具名) is False):
            raise RuntimeError('这个分叉不再持有该工具的权限')

    def 登记(名字:str,部署工具:object,执行:可调用)->bool:
        try:
            if isinstance(部署工具,dict):
                副本=dict(部署工具)
                副本['execute']=执行
                卸下=上下文.tools.register(副本)
            else:
                卸下=上下文.tools.register(部署工具)
            担保工具.add(名字)
            if callable(卸下):
                拆除器.append(卸下)
            return True
        except Exception as 错误:
            if 失败.登记失败记录 is None:
                object.__setattr__(失败,'登记失败记录',登记失败(名字,错误))#冻结记录只记第一次
            return False

    def 约束共享(档案:object)->bool|None:
        部署工具=部署(档案.名称)
        if 部署工具 is None:
            return None
        if 档案.无文件副作用:
            直通[档案.名称]=部署工具
            return None
        def 执行(参数:object,这次:object,档案:object=档案,部署工具:object=部署工具)->object:
            刷新=目标.刷新授权
            if 刷新 is not None:
                刷新()
            要求仍许可(档案.名称)
            输入=参数 if 线路json工具.是记录(参数) else {}
            调用=档案.解析调用(输入)
            if 调用 is None:
                raise RuntimeError('分叉只能把 '+档案.名称+' 用于它声明的路径')
            点名=调用.路径表
            if len(点名)==0 and 档案.默认工作区:
                点名=[目标.工作目录]
            规范=[]
            for 路径 in 点名:
                候选=文件系统.resolve(路径,{'cwd':目标.工作目录})
                if not 文件系统.contains(目标.获准根,候选):
                    raise RuntimeError('分叉只能读取获准工作区里的内容')
                规范.append(文件系统.processPath(候选))
            要求仍许可(档案.名称)
            执行体=部署工具['execute'] if isinstance(部署工具,dict) else 部署工具.execute
            return 执行体(调用.改写(规范),这次)
        if 登记(档案.名称,部署工具,执行):
            return True
        return None

    #view 档先换。读替换没装上就整次放弃
    读替换=None
    for 档案 in 共享工具档案表:
        if 档案.档位!='view':
            continue
        约束结果=约束共享(档案)
        if 档案.名称==读工具:
            读替换=约束结果
    if 部署(读工具) is not None and 读替换 is None:
        for 卸下 in reversed(拆除器):
            卸下()
        return None

    #write 档再换写入。换不上同样放弃
    if 目标.可写 is True:
        写部署=部署(写工具)
        def 执行(参数:object,这次:object,部署工具:object=写部署)->object:
            执行体=部署工具['execute'] if isinstance(部署工具,dict) else 部署工具.execute
            return 执行体(参数,这次)
        if 写部署 is None or not 登记(写工具,写部署,执行):
            for 卸下 in reversed(拆除器):
                卸下()
            return None

    #守卫和孩子执行。装不上就拆掉已换的工具
    def 描述(执行:object)->object:
        工具名=执行.工具名
        参数=执行.参数
        return 补上默认搜索根(目标.描述函数(执行),工具名,目标.工作目录)
    判定={}
    def 确认路径(执行:object)->list:
        事实=描述(执行)
        路径列=事实.路径表 or []
        获授=[]
        for 路径 in 路径列:
            候选=文件系统.resolve(路径,{'cwd':目标.工作目录})
            if 文件系统.contains(目标.获准根,候选):
                获授.append(路径)
        return 获授
    def 判定源(执行:object):
        令牌=执行.令牌
        if 令牌 is None or 描述(执行).路径表 is None:
            return
        try:
            判定[令牌]=确认路径(执行)
        except Exception:
            return
    上限=可写分叉上限 if 目标.可写 is True else 只读分叉上限
    def 孩子于(执行:object)->str|None:
        智能体=执行.智能体
        标识=None if 智能体 is None else (智能体.get('id') if isinstance(智能体,dict) else getattr(智能体,'id',None))
        if 标识==目标.孩子会话号:
            return 目标.孩子会话号
        return None
    def 可信(标识:str,工具名:str)->bool:
        if 目标.已授权判定 is not None and 目标.已授权判定(工具名) is False:
            return False
        if 工具名 in 担保工具:
            return True
        部署工具=直通.get(工具名)
        return 部署工具 is not None and 部署(工具名) is 部署工具
    def 授权路径(标识:str,路径:str,令牌:object)->bool:
        if 令牌 is None:
            return False
        获授=判定.get(令牌)
        return 获授 is not None and 路径 in 获授
    def 已装(标识:str)->bool:
        '这个孩子的上限还在不在'
        return 分叉.执行已装(标识)
    def 取这个上限(标识:str)->object:
        '这个孩子当前的上限'
        return 分叉.执行上限(标识)
    守卫=分叉工具守卫(守卫端口(孩子于,已装,可信,授权路径),取这个上限,描述)
    def 取上下文(标识:str)->object:
        '孩子自己的上下文'
        return 上下文
    def 登记守卫(上下文:object,守卫函数:可调用)->object:
        '挂上工具守卫'
        return 上下文.tools.guard(守卫函数)
    def 登记判定(上下文:object,源:object)->object:
        '有监听入口才登记判定'
        if hasattr(上下文,'on'):
            return 上下文.on('tools/pre-execute',源)
        return None
    def 记下上限(标识:str,上限值:object)->bool:
        '把这档上限记到注册表'
        return 分叉.安装执行(标识,上限值)
    def 放开上限(标识:str):
        '拆掉时放开这档上限'
        return 分叉.释放执行(标识)
    拆执行=安装孩子执行(
        孩子执行输入(目标.孩子会话号,上限,守卫,判定源),
        执行端口(取上下文,登记守卫,登记判定,记下上限,放开上限),
    )
    if 拆执行 is None:
        for 卸下 in reversed(拆除器):
            卸下()
        return None
    def 拆除():
        判定.clear()
        for 卸下 in reversed(拆除器):
            卸下()
        拆执行()
    return 拆除

def 安装宿主分叉执行(上下文:上下文,孩子会话标识:str,宿主:dict,失败:安装失败|None=None)->可调用|None:
    '从宿主服务给一个已公布的孩子装上限。缺服务就拒绝，不假装装上了'
    #没有活智能体或必要服务就不装
    if 失败 is None:
        失败=安装失败()
    智能体表=获取服务(上下文,'agents')
    if 智能体表 is None or not hasattr(智能体表,'get'):
        return None
    活智能体=智能体表.get(孩子会话标识)
    if 活智能体 is None:
        return None
    孩子上下文=活智能体.ctx if hasattr(活智能体,'ctx') else 活智能体.get('ctx')
    会话=活智能体.session if hasattr(活智能体,'session') else 活智能体.get('session')
    文件系统=获取服务(上下文,'fs')
    沙箱=获取服务(上下文,'sandboxPolicy')
    工具=获取服务(上下文,'tools')
    if 文件系统 is None or 沙箱 is None or 工具 is None or 孩子上下文 is None or 会话 is None:
        return None
    范围=getattr(孩子上下文,'scope',None)
    if 范围 is None:
        return None

    #工作目录和沙箱根解析不了就不装
    会话头=会话.header if hasattr(会话,'header') else 会话.get('header')
    工作目录=会话头.cwd if hasattr(会话头,'cwd') else (会话头.get('cwd') if isinstance(会话头,dict) else None)
    if 工作目录 is None:
        return None
    策略=沙箱.resolve({'session':会话})
    工作根=文件系统.resolve(策略.工作区根)

    #交给孩子执行
    def 再解析()->object:
        '这一步重新解析沙箱'
        return 沙箱.resolve({'session':会话})
    return 安装分叉执行(分叉执行目标(
        孩子会话标识,孩子上下文,范围,工作根,工作目录,再解析,
        文件系统,工具,宿主['forks'],宿主['describe'],
        宿主.get('write') is True,宿主.get('authorized'),宿主.get('refreshAuthorized'),
    ),失败)
