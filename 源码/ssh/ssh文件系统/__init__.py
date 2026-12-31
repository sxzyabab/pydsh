from __future__ import annotations
lazy import posixpath
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.工具 import 路径转文件url,二进制
lazy from ...基础设施.通用工具 import 重载运算符
lazy from ...文件系统.文件系统 import (
    文件系统,文件系统错误,读写失败,文件系统目标,文件元数据,路径元数据,目录子项,写结局,编辑结局,仅新建意图,
)
lazy from ..ssh import 线模式工具
lazy from ..ssh import (
    信息可空模式,
    路径信息可空模式,
    目录项模式,
    写结果模式,
    编辑结果模式,
)
lazy from ..ssh import ssh错误
if 仅类型检查:
    from ...文件系统.文件系统 import (
        解析选项,字节窗口,按版本替换意图,编辑请求,编辑守卫,
    )
    from ...沙盒.沙盒策略 import 沙箱政策

__all__=['ssh文件系统']

@dataclass
class 流分块:
    '校验后的文本流一块'
    已结束:bool
    文本:str


@dataclass
class 文本流把手:
    '既是迭代器又保留拉取与提前关闭：for 与 next() 都可用，结束时 StopIteration'
    拉取:object
    关闭远端:object

    def __iter__(自身)->文本流把手:
        '自身即迭代器'
        return 自身

    def __next__(自身)->str:
        '拉取下一块非空文本；远端 done 后结束迭代'
        块=自身.拉取()
        if 块 is None:
            raise StopIteration
        return 块

    def 下一个(自身)->str|None:
        '拉取下一块非空文本；远端 done 后返回 None'
        return 自身.拉取()

    def 返回(自身)->object:
        '消费方提前停止：流未自然结束则关远端迭代器，关失败不影响调用方'
        return 自身.关闭远端()

class ssh文件系统(文件系统):
    '与 SSH 子进程和沙箱提供方配对'
    依赖=['ssh','sandboxPolicy']
    def 沙箱模式(自身)->str|None:
        '读 sandboxPolicy.默认模式'
        return 自身.所属上下文.sandboxPolicy.默认模式
    def 解析(自身,路径:str,选项:解析选项|None=None)->文件系统目标:
        工作目录=None if 选项 is None else 选项.工作目录
        参数={'path':路径}
        if 工作目录 is not None:
            参数['cwd']=工作目录
        目标=自身('fs.resolve',参数,线模式工具.目标模式)
        return 文件系统目标(目标.目标键,目标.展示路径)
    def 进程路径(自身,目标:文件系统目标)->str:
        'targetKey 字符串'
        return str(目标.目标键)
    def 文件网址(自身,目标:文件系统目标)->str:
        '同一远端命名空间'
        return 路径转文件url(自身.进程路径(目标))
    def 包含(自身,父目标:文件系统目标,子目标:文件系统目标)->bool:
        'POSIX 相对路径判定'
        路径=posixpath.relpath(自身.进程路径(子目标),自身.进程路径(父目标))
        if 路径=='.':#同一目标的 relpath 是点，包含判断认空串
            路径=''
        return 路径=='' or (not 路径.startswith('../') and 路径!='..' and not posixpath.isabs(路径))
    def 状态(自身,目标:文件系统目标,信号:object=None)->文件元数据|None:
        '缺失则空'
        信息=自身('fs.stat',{'target':目标.转字典()},信息可空模式)
        if 信息 is None:
            return None
        return 文件元数据(信息.版本,信息.类型,信息.大小)
    def 链接状态(自身,路径:str,选项:解析选项|None=None,信号:object=None)->路径元数据|None:
        '不跟随末段链接'
        工作目录=None if 选项 is None else 选项.工作目录
        参数={'path':路径}
        if 工作目录 is not None:
            参数['cwd']=工作目录
        信息=自身('fs.lstat',参数,路径信息可空模式)
        if 信息 is None:
            return None
        return 路径元数据(信息.版本,信息.类型,信息.大小)
    def 读取文本(自身,目标:文件系统目标,信号:object=None)->str:
        def 字符串(待验:object)->str:
            '回包须为 z.string'
            if not isinstance(待验,str):
                raise ssh错误('需要字符串')
            return 待验
        return 自身('fs.readText',{'target':目标.转字典()},字符串)
    def 流文本(自身,目标:文件系统目标,信号:object=None)->文本流把手:
        '有界拉取并返回文本流把手'
        #fs.stream 记下标识，已结束供后续拉取与关闭共用；streamClose 回包按 z.null，不校验
        def 空结果(待验:object)->object:
            return 待验
        标识=自身('fs.stream',{'target':目标.转字典()},线模式工具.文本流标识模式)
        已结束=False

        #fs.next 缺 done 或 value，或类型不符，就拒绝
        def 下一块(待验:object)->流分块:
            if not isinstance(待验,dict) or 'done' not in 待验 or 'value' not in 待验:
                raise ssh错误('需要流分块')
            if not isinstance(待验['done'],bool) or not isinstance(待验['value'],str):
                raise ssh错误('需要流分块字段')
            return 流分块(待验['done'],待验['value'])

        def 下一个()->str|None:
            '拉取下一块非空文本；远端 done 后返回 None'
            nonlocal 已结束
            if 已结束:
                return None

            #远端会插入空 value，这种块不交给消费方
            while True:
                下一块结果=自身('fs.next',{'id':标识},下一块)
                已结束=下一块结果.已结束
                if len(下一块结果.文本)>0:
                    return 下一块结果.文本
                if 已结束:
                    return None

        def 返回()->object:
            '消费方提前停止：流未自然结束则关远端迭代器，关失败不影响调用方'
            if 已结束:
                return None
            try:
                自身('fs.streamClose',{'id':标识},空结果)
            except Exception:
                return None
            return None

        return 文本流把手(拉取=下一个,关闭远端=返回)
    def 读取字节(自身,目标:文件系统目标,最大字节:int,信号:object=None)->bytes:
        'base64 解码，返回字节'
        def base64值(待验:object)->str:
            '回包须为 z.base64'
            if not isinstance(待验,str):
                raise ssh错误('需要 base64')
            return 待验
        return 二进制.从base64(自身('fs.readBytes',{'target':目标.转字典(),'maxBytes':最大字节},base64值))
    def 读取字节范围(自身,目标:文件系统目标,范围:字节窗口,信号:object=None)->bytes:
        'offset/length，返回字节'
        def base64值(待验:object)->str:
            '回包须为 z.base64'
            if not isinstance(待验,str):
                raise ssh错误('需要 base64')
            return 待验
        参数={'target':目标.转字典(),'offset':范围.偏移,'length':范围.长度}
        return 二进制.从base64(自身('fs.readRange',参数,base64值))
    def 列目录(自身,目标:文件系统目标,信号:object=None)->list:
        条目表=自身('fs.list',{'target':目标.转字典()},目录项模式)
        结果=[]
        for 条目 in 条目表:
            子目标=文件系统目标(条目.目标.目标键,条目.目标.展示路径)
            结果.append(目录子项(条目.名称,条目.类型,子目标,条目.版本,条目.大小))
        return 结果
    def 写文本(自身,目标:文件系统目标,内容:str,期望:仅新建意图|按版本替换意图|None=None,沙箱政策:沙箱政策|None=None,信号:object=None)->写结局:
        '把已解析政策转成线协议字典后发给辅助程序'
        政策=沙箱政策 if 沙箱政策 is not None else 自身.所属上下文.sandboxPolicy.解析()
        政策参数={'mode':政策.模式,'workspaceRoot':政策.工作区根}
        if 政策.附加可写根 is not None:
            政策参数['additionalWritableRoots']=list(政策.附加可写根)
        if 政策.会话号 is not None:
            政策参数['sessionId']=政策.会话号
        参数={'target':目标.转字典(),'content':内容,'policy':政策参数}
        if 期望 is not None:
            if type(期望) is 仅新建意图:
                参数['expected']={'kind':'createIfAbsent'}
            else:
                参数['expected']={'kind':'replaceIfVersion','version':期望.版本}
        结局=自身('fs.write',参数,写结果模式)
        return 写结局(结局.操作,结局.版本,结局.之前,结局.之后)
    def 编辑文本(自身,目标:文件系统目标,编辑:编辑请求,期望:编辑守卫|None=None,沙箱政策:沙箱政策|None=None,信号:object=None)->编辑结局:
        '把已解析政策转成线协议字典后发给辅助程序'
        政策=沙箱政策 if 沙箱政策 is not None else 自身.所属上下文.sandboxPolicy.解析()
        政策参数={'mode':政策.模式,'workspaceRoot':政策.工作区根}
        if 政策.附加可写根 is not None:
            政策参数['additionalWritableRoots']=list(政策.附加可写根)
        if 政策.会话号 is not None:
            政策参数['sessionId']=政策.会话号
        参数={'target':目标.转字典(),'edit':编辑.转字典(),'policy':政策参数}
        if 期望 is not None:
            参数['expected']={'version':期望.版本}
        结局=自身('fs.edit',参数,编辑结果模式)
        return 编辑结局(结局.版本,结局.之前,结局.之后)
    @重载运算符('()')
    def 调用(自身,方法:str,参数:dict,模式:可调用)->object:
        '成功返回经模式校验的结果。协议已经把 FS_* 收成文件系统类型，其余 SSH 失败收成读写失败'
        try:
            return 自身.所属上下文.ssh.请求(方法,参数,模式)
        except 文件系统错误:
            raise
        except ssh错误 as 错误:
            raise 读写失败(str(错误)) from 错误

default=ssh文件系统
