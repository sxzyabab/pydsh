'嵌入式入口：建一棵树、开会话、拆除。不占标准流，也不占退出权'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
import os,threading,uuid
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 建私有目录
from .异常 import 嵌入错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['建根上下文','嵌入树','建树','模型选项']


@数据类(frozen=True)
class 模型选项:
    '创建或恢复智能体时的提供方与模型'
    提供方:object=None
    模型:object=None

    def 成字典(自身)->dict:
        '交给 agents 或桥前按原键组回；没给的键不写'
        结果={}
        if 自身.提供方 is not None:
            结果['provider']=自身.提供方
        if 自身.模型 is not None:
            结果['model']=自身.模型
        return 结果


def 建根上下文(主目录:str)->上下文:
    '建根上下文，并提供解析到这一棵树用户数据根的 dshHomePath'
    from ...依赖.cordis import 上下文 as 上下文类
    建私有目录(主目录)
    def 主目录路径(*分段:object)->str:
        '把路径分段拼到本树主目录上'
        return os.path.join(主目录,*分段)
    #根上下文自带反射、注册表、事件、日志与根纤程
    上下文=上下文类()
    上下文.提供服务('dshHomePath',主目录路径)#插件读主目录时要用
    return 上下文


class 嵌入树:
    '一棵可被函数调用的最小程序集。开始、开会话、拆除'
    def __init__(自身,主目录:str,工作根:str,额外条目:list|None=None,收集:可调用|None=None):
        '记下数据根、工作目录与额外条目'
        自身.主目录=主目录
        自身.工作根=工作根
        自身.额外条目=list(额外条目) if 额外条目 is not None else []#表面前缀
        自身.收集=收集#插件调试页的收集器
        自身.上下文=None#已开始的树
        自身.锁=threading.Lock()#开始与拆除互斥

    def 开始(自身)->上下文:
        '建根上下文并装上基础条目与额外条目。幂等，返回上下文'
        with 自身.锁:
            if 自身.上下文 is not None:
                return 自身.上下文
            from .条目 import 基础条目
            from .装配 import 装上条目
            上下文=建根上下文(自身.主目录)
            条目=自身.额外条目+基础条目(自身.主目录,自身.工作根)
            装上条目(上下文,条目,'嵌入式插件',None,自身.收集)
            自身.上下文=上下文#开始之后才记下
            return 上下文

    def 取服务(自身,名:str)->object:
        '取树上的服务；没开始则先开始'
        return 自身.开始().获取服务(名,False)

    def 开会话(自身,会话号:str|None=None,工作目录:str|None=None,提供方:object=None,模型:object=None)->object:
        '经 agents 服务创建一只智能体。返回智能体对象'
        from ...内核.会话 import 会话标识
        上下文=自身.开始()
        服务=上下文.获取服务('agents',False)
        if 服务 is None:
            raise 嵌入错误('嵌入式树没有 agents 服务，不能创建会话')
        号=会话号 if 会话号 is not None else 'session-'+uuid.uuid4().hex
        目录=工作目录 if 工作目录 is not None else 自身.工作根
        句柄=服务.创建({
            'sessionId':会话标识(号),
            'meta':{'cwd':目录},
            'agentOptions':模型选项(提供方,模型).成字典(),
        })
        return 句柄.智能体

    def 拆除(自身):
        '拆掉整棵树。幂等，失败原样抛出'
        with 自身.锁:
            上下文=自身.上下文
            自身.上下文=None
        if 上下文 is None:
            return
        上下文.纤程.拆除()


def 建树(主目录:str,工作根:str,额外条目:list|None=None,收集:可调用|None=None)->嵌入树:
    '建一棵已经开始的嵌入式树'
    树=嵌入树(主目录,工作根,额外条目,收集)
    树.开始()
    return 树
