'宿主文件系统实现'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import os
import sys
import threading
from dataclasses import dataclass
from urllib.request import pathname2url
from ...依赖.schemastery import 字符串字段,数字字段
from ...基础设施.通用工具 import utf8字节数
from ..文件系统 import (
    文件系统,路径不存在,不是普通文件,版本过期,尚未观察,
    文件系统目标,文件元数据,路径元数据,目录子项,
    仅新建意图,按版本替换意图,写结局,编辑守卫,编辑结局,
)
from . import 文件读写
from .异常 import 本地文件系统错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...沙盒.沙盒策略 import 沙箱政策
    from ..文件系统 import 解析选项,字节窗口,编辑请求
    from .文件读写 import 本地目标

默认diff基准最大字节=10*1024*1024
最大diff基准字节=sys.maxsize
配置模式={
    'cwd':字符串字段(默认值=os.getcwd()),
    'diffBasisMaxBytes':数字字段(默认值=默认diff基准最大字节),
}

__all__=['本地文件系统','配置模式','本地文件系统错误']

@dataclass(frozen=True)
class 本地配置:
    '构造时从配置读出的工作目录和 diff 基准上限'
    工作目录:str
    diff基准最大字节:int

@dataclass
class 锁表条目:
    '一个目标键上的互斥，以及还没离开临界区的次数'
    互斥锁:object
    等待:int

class 本地文件系统(文件系统):
    '宿主后端；相对路径用 cwd，diff 上限不超过 sys.maxsize。'
    Config=配置模式

    def __init__(自身,ctx:上下文,配置:dict):
        '读配置，校验 diff 基准上限，准备按目标键串行的锁表'
        super().__init__(ctx)
        工作目录=配置['cwd']
        上限=配置['diffBasisMaxBytes']
        if isinstance(上限,bool):
            raise 本地文件系统错误(f'fs-local：diffBasisMaxBytes 必须是不超过 {最大diff基准字节} 的正整数')
        if isinstance(上限,float) and 上限.is_integer():
            上限=int(上限)
        if not isinstance(上限,int) or 上限<=0 or 上限>最大diff基准字节:
            raise 本地文件系统错误(f'fs-local：diffBasisMaxBytes 必须是不超过 {最大diff基准字节} 的正整数')
        自身.配置=本地配置(工作目录,上限)
        自身.锁表={}
        自身.锁表锁=threading.Lock()

    def 带锁(自身,路径:str,操作:可调用)->写结局|编辑结局:
        '同一路径上的操作排队执行。没有等待者时从锁表摘掉'
        with 自身.锁表锁:
            条目=自身.锁表[路径] if 路径 in 自身.锁表 else None
            if 条目 is None:
                条目=锁表条目(threading.Lock(),0)
                自身.锁表[路径]=条目
            条目.等待+=1
            互斥=条目.互斥锁
        互斥.acquire()
        try:
            return 操作()
        finally:
            互斥.release()
            with 自身.锁表锁:
                条目.等待-=1
                if 条目.等待==0 and 路径 in 自身.锁表 and 自身.锁表[路径] is 条目:
                    del 自身.锁表[路径]

    def 解析(自身,路径:str,选项:解析选项|None=None)->文件系统目标:
        '解析路径。返回文件系统目标'
        工作目录=自身.配置.工作目录
        if 选项 is not None and 选项.工作目录 is not None:
            工作目录=选项.工作目录
        本地=文件读写.目标解析工具.解析(工作目录,路径)
        return 文件系统目标(本地.路径,本地.展示)

    def 进程路径(自身,目标:文件系统目标)->str:
        '本地后端的已解析路径可直接交给子进程'
        return str(文件读写.本地目标.从原始(目标).路径)

    def 宿主路径转进程路径(自身,宿主路径:str)->str|None:
        '绝对宿主路径规范成进程路径。相对路径没有映射'
        if not os.path.isabs(宿主路径):
            return None
        return os.path.abspath(宿主路径)

    def 文件网址(自身,目标:文件系统目标)->str:
        '把进程路径编成 file URL'
        绝对=os.path.abspath(自身.进程路径(目标))
        网址路径=pathname2url(绝对)
        if 网址路径.startswith('//'):
            return 'file:'+网址路径
        return 'file://'+网址路径

    def 包含(自身,父目标:文件系统目标,子目标:文件系统目标)->bool:
        '子路径没有逃出父路径时为真'
        try:
            相对=os.path.relpath(自身.进程路径(子目标),自身.进程路径(父目标))
        except ValueError:#不同盘符
            return False
        if len(相对)==0 or 相对=='.':
            return True
        return 相对!='..' and not 相对.startswith('..'+os.sep) and not os.path.isabs(相对)

    def 状态(自身,目标:文件系统目标)->文件元数据|None:
        '目标不存在时为 None'
        信息=文件读写.状态读取工具.状态(文件读写.本地目标.从原始(目标).路径)
        if 信息 is None:
            return None
        return 文件元数据(信息.版本,信息.类型,信息.大小)

    def 链接状态(自身,路径:str,选项:解析选项|None=None)->路径元数据|None:
        '不跟随末段链接'
        if len(路径.strip())==0:
            raise 路径不存在('路径必须是非空字符串')
        工作目录=自身.配置.工作目录
        if 选项 is not None and 选项.工作目录 is not None:
            工作目录=选项.工作目录
        信息=文件读写.状态读取工具.链接状态(os.path.abspath(os.path.join(工作目录,路径)))
        if 信息 is None:
            return None
        return 路径元数据(信息.版本,信息.类型,信息.大小)

    def 读取文本(自身,目标:文件系统目标)->str:
        return 文件读写.文本读取工具.读取整文件文本(文件读写.本地目标.从原始(目标))

    def 流文本(自身,目标:文件系统目标)->object:
        return 文件读写.文本读取工具.流整文件文本(文件读写.本地目标.从原始(目标))

    def 读取字节(自身,目标:文件系统目标,最大字节:int)->bytes:
        return 文件读写.文本读取工具.读取整文件字节(文件读写.本地目标.从原始(目标),最大字节)

    def 读取字节范围(自身,目标:文件系统目标,范围:字节窗口,信号:object=None)->bytes:
        '读一段字节。范围由调用方校验，越过末尾时截短'
        return 文件读写.文本读取工具.读取字节范围(文件读写.本地目标.从原始(目标),范围.偏移,范围.长度)

    def 列目录(自身,目标:文件系统目标)->list:
        '列举直接子项'
        结果=[]
        for 条目 in 文件读写.状态读取工具.列目录(文件读写.本地目标.从原始(目标)):
            结果.append(目录子项(
                条目.名称,条目.类型,文件系统目标(条目.目标.路径,条目.目标.展示),
                条目.版本,条目.大小,
            ))
        return 结果

    def 写文本(自身,目标:文件系统目标,内容:str,期望:仅新建意图|按版本替换意图|None=None,沙箱政策:沙箱政策|None=None)->写结局:
        '原子写入整文件，裸后端忽略沙箱政策'
        本地=文件读写.本地目标.从原始(目标)

        def 操作()->写结局:
            '在该目标的锁里写入'
            既有=文件读写.状态读取工具.状态(本地.路径)
            if 既有 is not None and 既有.类型!='file':
                raise 不是普通文件(f'不能写入「{本地.展示}」：不是普通文件')
            if type(期望) is 按版本替换意图:
                if 既有 is None:
                    raise 版本过期(f'不能写入「{本地.展示}」：文件已不存在')
                if 既有.版本!=期望.版本:
                    raise 版本过期(f'不能写入「{本地.展示}」：文件在读取之后已改变')
            elif type(期望) is 仅新建意图 and 既有 is not None:
                raise 尚未观察(f'尚未读取「{本地.展示}」，不能覆盖既有文件')
            可diff=既有 is not None and utf8字节数(内容)<自身.配置.diff基准最大字节
            之前=文件读写.文本读取工具.为diff读取文本(本地.路径,自身.配置.diff基准最大字节) if 可diff else None
            文件读写.原子写入工具.原子写文件(
                本地.路径,
                内容,
                既有.权限 if 既有 is not None else None,
                本地.展示 if type(期望) is 仅新建意图 else None,
            )
            return 写结局(
                'update' if 既有 is not None else 'create',
                自身.写后版本(本地),
                之前,
                文件读写.行尾工具.规范(内容),
            )
        return 自身.带锁(本地.路径,操作)

    def 编辑文本(自身,目标:文件系统目标,编辑:编辑请求,期望:编辑守卫|None=None,沙箱政策:沙箱政策|None=None)->编辑结局:
        '原子字面量编辑，裸后端忽略沙箱政策'
        本地=文件读写.本地目标.从原始(目标)

        def 操作()->编辑结局:
            '在该目标的锁里编辑'
            既有=文件读写.状态读取工具.状态(本地.路径)
            if 既有 is None:
                raise 版本过期(f'不能编辑「{本地.展示}」：文件在读取之后已改变')
            if 既有.类型!='file':
                raise 不是普通文件(f'不能编辑「{本地.展示}」：不是普通文件')
            if 期望 is not None and 既有.版本!=期望.版本:
                raise 版本过期(f'不能编辑「{本地.展示}」：文件在读取之后已改变')
            原始=文件读写.文本读取工具.为编辑读取(本地.路径,本地.展示)
            编后=文件读写.编辑工具.应用字面量编辑(
                原始.内容,编辑.旧串,编辑.新串,编辑.全部替换,本地.展示,
            )
            文件读写.原子写入工具.原子写文件(本地.路径,文件读写.行尾工具.恢复(编后,原始.行尾),既有.权限)
            return 编辑结局(自身.写后版本(本地),原始.内容,编后)
        return 自身.带锁(本地.路径,操作)

    def 写后版本(自身,本地:本地目标)->str:
        '写入后取版本。探测不到时用 missing: 加路径'
        之后=文件读写.状态读取工具.状态(本地.路径)
        return 之后.版本 if 之后 is not None else f'missing:{本地.路径}'

default=本地文件系统
