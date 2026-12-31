'标签类型登记。扩展可以盖住内建，卸掉后再回来'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy import fnmatch
lazy from dataclasses import dataclass as 数据类
lazy from urllib.parse import urlparse as 解析网址
lazy from ..异常 import 右侧侧栏错误
if 仅类型检查:
    from ....依赖.cordis import 上下文

@数据类(frozen=True)
class 标签候选:
    '打开地址时比过的定义、优先级、匹配长度和登记序'
    定义:object
    优先秩:object
    长度:int
    登记序:object

__all__=['右侧侧栏标签注册表','默认优先级带','优先级秩','类型表变了']

默认优先级带='extension'
优先级秩={'extension':3,'builtin':2,'fallback':1}
类型表变了='sidebar-right/tabs-changed'#右侧侧栏标签注册表广播


def 编译匹配(模式:str)->可调用:
    '含冒号匹配整段地址，否则匹配路径；没有斜杠时只匹配文件名'
    整址=':' in 模式
    折=模式.casefold()

    def 测(地址:str)->bool:
        '这一条模式是否认这个地址'
        if 整址:
            return fnmatch.fnmatchcase(地址.casefold(),折)
        try:
            解析=解析网址(地址)
        except ValueError:
            return False
        if 解析.scheme=='':
            return False
        路径=解析.path
        if '/' in 模式:
            return fnmatch.fnmatchcase(路径.casefold(),折)
        基名=路径.rsplit('/',1)[-1]
        return fnmatch.fnmatchcase(基名.casefold(),折)

    return 测


class 右侧侧栏标签注册表:
    '按种类持有生效定义。扩展在场时内建退到影子里'

    def __init__(自身,上下文:上下文):
        '登记寿命挂在这个上下文的副作用上'
        自身.上下文=上下文
        自身.种类表={}
        自身.标识集=set()
        自身.登记序=0
        自身.缓存=()
        自身.向导条目=()

    def 登记(自身,标识:str,种类:str,标题:可调用,优先:str=默认优先级带,
             模式表:tuple=(),可打开:可调用|None=None,保留挂载:bool=False,
             多开:bool=False,向导表:tuple=())->可调用:
        '登记一种类型，返回拆除器。向导表每项是发给界面的入口描述'
        入口标识=[入口['id'] for 入口 in 向导表]
        if len(set(入口标识))!=len(入口标识):
            raise 右侧侧栏错误('右侧侧栏：向导入口标识在 "'+标识+'" 里重复')
        带=优先
        if 标识 in 自身.标识集:
            raise 右侧侧栏错误('右侧侧栏：标签类型标识 "'+标识+'" 已经登记')
        持有=自身.种类表.get(种类)
        可共存=持有 is not None and 带!='fallback' and 持有['inForce']['band']!='fallback' and 持有['inForce']['band']!=带 and 持有['shadowed'] is None
        if 持有 is not None and not 可共存:
            raise 右侧侧栏错误('右侧侧栏：标签种类 "'+种类+'" 已经登记（'+持有['inForce']['band']+'）')
        自身.登记序+=1
        定义={'id':标识,'kind':种类,'title':标题}
        if 多开:
            定义['multiple']=True
        if len(模式表)>0:
            定义['patterns']=list(模式表)
        if 可打开 is not None:
            定义['canOpen']=可打开
        if 保留挂载:
            定义['keepMounted']=True
        if len(向导表)>0:
            定义['guide']=list(向导表)
        条目={
            'definition':定义,
            'band':带,
            'matchers':[{'pattern':模式,'test':编译匹配(模式)} for 模式 in 模式表],
            'order':自身.登记序,
        }

        def 效应()->可调用:
            '挂进表，卸的时候再摘掉'
            自身.标识集.add(标识)
            槽=自身._进入(种类,条目)
            自身._刷新()

            def 拆除():
                '离开这个种类'
                自身.标识集.discard(标识)
                自身._离开(种类,槽,条目)
                自身._刷新()

            return 拆除

        拆=自身.上下文.副作用(效应,'sidebarRight.tabs.register('+json.dumps(标识)+')')

        def 对外拆除():
            '再拆一次也没有事'
            拆()

        return 对外拆除

    register=登记

    def _进入(自身,种类:str,条目:dict)->dict:
        '更高的带成为生效项'
        持有=自身.种类表.get(种类)
        if 持有 is None:
            槽={'inForce':条目,'shadowed':None}
            自身.种类表[种类]=槽
            return 槽
        if 优先级秩[条目['band']]>优先级秩[持有['inForce']['band']]:
            持有['shadowed']=持有['inForce']
            持有['inForce']=条目
        else:
            持有['shadowed']=条目
        return 持有

    def _离开(自身,种类:str,槽:dict,条目:dict):
        '影子里的内建重新生效。种类空了就删槽'
        if 槽['inForce'] is not 条目:
            槽['shadowed']=None
            return
        if 槽['shadowed'] is None:
            del 自身.种类表[种类]
            return
        槽['inForce']=槽['shadowed']
        槽['shadowed']=None

    def _生效(自身)->list:
        '生效登记，按登记顺序'
        def 取登记序(项:dict)->int:
            '登记早的排前面'
            return 项['order']
        表=[槽['inForce'] for 槽 in 自身.种类表.values()]
        表.sort(key=取登记序)
        return 表

    def 条目(自身)->tuple:
        '生效定义，引用保持稳定直到下一次变更'
        return 自身.缓存

    def 订(自身,监听:可调用)->object:
        '类型或向导入口变了就通知。广播不带载荷，监听不收参数'
        return 自身.上下文.监听(类型表变了,监听)

    def 向导(自身)->tuple:
        '向导入口，按 order'
        return 自身.向导条目

    def 取(自身,种类:str)->dict|None:
        '这个种类当前生效的定义'
        槽=自身.种类表.get(种类)
        if 槽 is None:
            return None
        return 槽['inForce']['definition']

    def 候选(自身,地址:str)->tuple:
        '能打开这个地址的类型，优者在前'
        排名=[]
        for 项 in 自身._生效():
            长度=-1
            for 匹配 in 项['matchers']:
                if 匹配['test'](地址) and len(匹配['pattern'])>长度:
                    长度=len(匹配['pattern'])
            if 长度<0:
                continue
            定义=项['definition']
            if 定义.get('canOpen') is not None and not 定义['canOpen'](地址):
                continue
            排名.append(标签候选(定义=定义,优先秩=优先级秩[项['band']],长度=长度,登记序=项['order']))
        def 取候选排序键(项:标签候选)->tuple:
            '秩高、匹配长、登记早的排前面'
            return (-项.优先秩,-项.长度,项.登记序)
        排名.sort(key=取候选排序键)
        return tuple(项.定义 for 项 in 排名)

    def 认领(自身,地址:str,种类:str|None=None)->dict:
        '决定谁来打开。点了种类就不再看模式'
        if 种类 is not None:
            定义=自身.取(种类)
            if 定义 is None:
                raise 右侧侧栏错误('右侧侧栏：标签类型 "'+种类+'" 尚未登记')
            if 定义.get('canOpen') is not None and not 定义['canOpen'](地址):
                raise 右侧侧栏错误('右侧侧栏：标签类型 "'+种类+'" 拒绝地址 "'+地址+'"')
            return {'kind':种类,'contentId':地址,'title':定义['title'](地址)}
        排名=自身.候选(地址)
        if len(排名)==0:
            raise 右侧侧栏错误('右侧侧栏：没有标签类型认领地址 "'+地址+'"')
        选中=排名[0]
        return {'kind':选中['kind'],'contentId':地址,'title':选中['title'](地址)}

    def _刷新(自身):
        '重建缓存并广播，读者下次读条目时再取'
        生效=自身._生效()
        自身.缓存=tuple(项['definition'] for 项 in 生效)
        入口=[]
        for 定义 in 自身.缓存:
            for 项 in (定义['guide'] if 定义.get('guide') is not None else ()):
                盒子=dict(项)
                盒子['kind']=定义['kind']
                盒子['providerId']=定义['id']
                入口.append(盒子)
        def 取登记序(项:dict)->object:
            '登记早的排前面'
            return 项['order']
        入口.sort(key=取登记序)
        自身.向导条目=tuple(入口)
        自身.上下文.广播(类型表变了)
