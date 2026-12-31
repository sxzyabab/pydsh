'宿主操作共用的环境：服务取用、存储域、路径解析与登记跟踪'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Any
lazy import threading
lazy from pydantic import ConfigDict,RootModel
lazy from ...存储.存储域 import 域声明,域表
lazy from ...文件系统.文件系统 import 解析选项
if 仅类型检查:
    from ...文件系统.文件系统 import 文件系统,文件系统目标
    from ...会话.工作目录 import 工作目录插件

__all__=['存储域规格','宿主操作环境','任意存储值']


class 任意存储值(RootModel[Any]):
    '每插件一条 JSON 对象。任意值不逐项校验，只确认它能读回来'
    model_config=ConfigDict(frozen=True)#RootModel 不接受 extra


存储域规格=域声明(
    名称='claude_code_mods',
    版本=1,
    表声明项=(('store',域表(任意存储值)),),
)

class 宿主操作环境:
    '一次宿主操作表构建里共用的上下文、别名与已登记资源'
    def __init__(自身,选项:dict):
        '选项里的 ctx 是插件上下文'
        自身.上下文=选项['ctx']
        自身.别名=选项['aliases']
        自身.选项=选项
        自身.域盒={'域':None}#存储域只打开一次
        自身.域锁=threading.Lock()
        自身.存储写锁={}#每个插件一把，串起读改写
        自身.写锁总=threading.Lock()

    def 获取服务(自身,服务名:str,从:object=None)->object|None:
        '从给定上下文获取服务。没给就用插件上下文'
        从哪=自身.上下文 if 从 is None else 从
        获取=getattr(从哪,'获取服务',None)
        if callable(获取):
            return 获取(服务名,False)
        return getattr(从哪,服务名,None)

    def 存储(自身)->object:
        '打开 claude_code_mods 域'
        with 自身.域锁:
            if 自身.域盒['域'] is not None:
                return 自身.域盒['域']
            设施=自身.获取服务('storageDomain')
            if 设施 is None:
                raise RuntimeError('$.store 需要存储域服务，这次部署没有装上')
            打开=设施.open(存储域规格)
            def 关闭():
                '插件卸掉时关闭域'
                打开.close()
            def 登记关闭():
                '副作用体立刻执行，返回的函数才是拆除器'
                return 关闭
            自身.上下文.副作用(登记关闭,'claude-code-mods: 关闭存储域')
            自身.域盒['域']=打开
            return 打开

    def 目录服务(自身)->工作目录插件:
        'workingDirectory。这个包没有把它再实现一遍'
        服务=自身.获取服务('workingDirectory')
        if 服务 is None:
            raise RuntimeError('$.session.cwd 以及按会话的目录操作需要 workingDirectory，这次部署没有装上')
        return 服务

    def 当前目录(自身,智能体:object)->str|None:
        '没有智能体就没有会话目录'
        if 智能体 is None:
            return None
        return 自身.目录服务().确保目录(智能体)

    def 文件系统(自身)->文件系统:
        '文件系统服务'
        服务=自身.获取服务('fs')
        if 服务 is None:
            raise RuntimeError('$.fs 需要文件系统服务，这次部署没有装上')
        return 服务

    def 目标(自身,路径:str,智能体:object|None)->文件系统目标:
        '相对会话目录解析路径'
        目录=自身.当前目录(智能体)
        return 自身.文件系统().解析(路径,解析选项(目录))

    def 跟踪(自身,拆除:可调用,智能体:object|None):
        '登记的命令和工具按会话收着，桥卸掉时拆掉'
        会话键='' if 智能体 is None else 智能体.session.id#没有会话用空键
        拥有=自身.选项['registrations'].get(会话键)
        if 拥有 is None:
            拥有=set()
            自身.选项['registrations'][会话键]=拥有
        拥有.add(拆除)

    def 串行存储(自身,插件:str,写入:可调用):
        '同一个插件的存储写一次只跑一个'
        with 自身.写锁总:
            锁=自身.存储写锁.get(插件)
            if 锁 is None:
                锁=threading.Lock()
                自身.存储写锁[插件]=锁
        with 锁:
            写入()

    def 重画(自身,智能体:object|None):
        '有条带时请它稍后重画'
        再画=自身.选项.get('redraw')
        if 智能体 is not None and 再画 is not None:
            再画(智能体.session.id)

    def 投影(自身,会话:object,投影键:str)->object|None:
        '读一个投影。没装注册表或没这个投影则 None'
        注册表=自身.获取服务('sessionProjections')
        if 注册表 is None:
            return None
        return 注册表.状态(会话,投影键)

    def 要求智能体(自身,操作上下文:dict,操作:str)->object:
        '这次事件必须有会话'
        绑定=操作上下文['binding']
        智能体=绑定.get('agent') if isinstance(绑定,dict) else None
        if 智能体 is None:
            raise RuntimeError('$.'+操作+' 需要会话，这次事件没有')
        return 智能体

    def 从智能体获取(自身,智能体:object|None,服务名:str)->object|None:
        '优先用智能体上下文，这样登记落在它的作用域层'
        从=智能体.ctx if 智能体 is not None and getattr(智能体,'ctx',None) is not None else 自身.上下文
        return 自身.获取服务(服务名,从)
