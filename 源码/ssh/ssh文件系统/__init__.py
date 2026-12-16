import posixpath
from dataclasses import dataclass
from ...依赖.工具 import 路径转文件url,二进制
from ...文件系统.文件系统 import 文件系统
from ...文件系统.文件系统 import 文件系统错误,读写失败
from ..ssh import (
    目标模式,
    信息可空模式,
    路径信息可空模式,
    文本流标识模式,
    目录项模式,
    写结果模式,
    编辑结果模式,
)
from ..ssh import ssh错误

__all__=['ssh文件系统']

@dataclass
class 文本流把手:
    '既是迭代器又保留拉取与提前关闭：for 与 next() 都可用，结束时 StopIteration'
    拉取:object
    关闭远端:object

    def __iter__(自身):
        '自身即迭代器'
        return 自身

    def __next__(自身):
        '拉取下一块非空文本；远端 done 后结束迭代'
        块=自身.拉取()
        if 块 is None:
            raise StopIteration
        return 块

    def 下一个(自身):
        '拉取下一块非空文本；远端 done 后返回 None'
        return 自身.拉取()

    def 返回(自身):
        '消费方提前停止：流未自然结束则关远端迭代器，关失败不影响调用方'
        return 自身.关闭远端()

class ssh文件系统(文件系统):
    '与 SSH 子进程和沙箱提供方配对'
    依赖=['ssh','sandboxPolicy']
    def 沙箱模式(自身):
        '读 sandboxPolicy.defaultMode'
        return 自身.所属上下文.sandboxPolicy.defaultMode
    def 解析(自身,路径,选项=None):
        工作目录=选项['cwd'] if 选项 is not None and 'cwd' in 选项 else None
        参数={'path':路径}
        if 工作目录 is not None:
            参数['cwd']=工作目录
        return 自身.调用('fs.resolve',参数,目标模式)
    def 进程路径(自身,目标):
        'targetKey 字符串'
        return str(目标['targetKey'])
    def 文件网址(自身,目标):
        '同一远端命名空间'
        return 路径转文件url(自身.进程路径(目标))
    def 包含(自身,父目标,子目标):
        'POSIX 相对路径判定'
        路径=posixpath.relpath(自身.进程路径(子目标),自身.进程路径(父目标))
        if 路径=='.':#同一目标的 relpath 是点，包含判断认空串
            路径=''
        return 路径=='' or (not 路径.startswith('../') and 路径!='..' and not posixpath.isabs(路径))
    def 状态(自身,目标,信号=None):
        '缺失则空'
        return 自身.调用('fs.stat',{'target':目标},信息可空模式)
    def 链接状态(自身,路径,选项=None,信号=None):
        '不跟随末段链接'
        工作目录=选项['cwd'] if 选项 is not None and 'cwd' in 选项 else None
        参数={'path':路径}
        if 工作目录 is not None:
            参数['cwd']=工作目录
        return 自身.调用('fs.lstat',参数,路径信息可空模式)
    def 读取文本(自身,目标,信号=None):
        def 字符串(待验):
            '回包须为 z.string'
            if not isinstance(待验,str):
                raise ssh错误('需要字符串')
            return 待验
        return 自身.调用('fs.readText',{'target':目标},字符串)
    def 流文本(自身,目标,信号=None):
        '有界拉取并返回文本流把手'
        #fs.stream 记下标识，已结束供后续拉取与关闭共用；streamClose 回包按 z.null，不校验
        def 空结果(待验):
            return 待验
        标识=自身.调用('fs.stream',{'target':目标},文本流标识模式)
        已结束=False

        #fs.next 缺 done 或 value，或类型不符，就拒绝
        def 下一块(待验):
            if not isinstance(待验,dict) or 'done' not in 待验 or 'value' not in 待验:
                raise ssh错误('需要流分块')
            if not isinstance(待验['done'],bool) or not isinstance(待验['value'],str):
                raise ssh错误('需要流分块字段')
            return 待验

        def 下一个():
            '拉取下一块非空文本；远端 done 后返回 None'
            nonlocal 已结束
            if 已结束:
                return None

            #远端会插入空 value，这种块不交给消费方
            while True:
                下一块结果=自身.调用('fs.next',{'id':标识},下一块)
                已结束=下一块结果['done']
                if len(下一块结果['value'])>0:
                    return 下一块结果['value']
                if 已结束:
                    return None

        def 返回():
            '消费方提前停止：流未自然结束则关远端迭代器，关失败不影响调用方'
            if 已结束:
                return None
            try:
                自身.调用('fs.streamClose',{'id':标识},空结果)
            except Exception:
                return None
            return None

        return 文本流把手(拉取=下一个,关闭远端=返回)
    def 读取字节(自身,目标,最大字节,信号=None):
        'base64 解码，返回字节'
        def base64值(待验):
            '回包须为 z.base64'
            if not isinstance(待验,str):
                raise ssh错误('需要 base64')
            return 待验
        return 二进制.从base64(自身.调用('fs.readBytes',{'target':目标,'maxBytes':最大字节},base64值))
    def 读取字节范围(自身,目标,范围,信号=None):
        'offset/length，返回字节'
        def base64值(待验):
            '回包须为 z.base64'
            if not isinstance(待验,str):
                raise ssh错误('需要 base64')
            return 待验
        参数={'target':目标,'offset':范围['offset'],'length':范围['length']}
        return 二进制.从base64(自身.调用('fs.readRange',参数,base64值))
    def 列目录(自身,目标,信号=None):
        return 自身.调用('fs.list',{'target':目标},目录项模式)
    def 写文本(自身,目标,内容,期望=None,沙箱政策=None,信号=None):
        '把已解析政策转成线协议字典后发给辅助程序'
        政策=沙箱政策 if 沙箱政策 is not None else 自身.所属上下文.sandboxPolicy.解析()
        政策参数={'mode':政策.模式,'workspaceRoot':政策.工作区根}
        if 政策.附加可写根 is not None:
            政策参数['additionalWritableRoots']=list(政策.附加可写根)
        if 政策.会话号 is not None:
            政策参数['sessionId']=政策.会话号
        参数={'target':目标,'content':内容,'policy':政策参数}
        if 期望 is not None:
            参数['expected']=期望
        return 自身.调用('fs.write',参数,写结果模式)
    def 编辑文本(自身,目标,编辑,期望=None,沙箱政策=None,信号=None):
        '把已解析政策转成线协议字典后发给辅助程序'
        政策=沙箱政策 if 沙箱政策 is not None else 自身.所属上下文.sandboxPolicy.解析()
        政策参数={'mode':政策.模式,'workspaceRoot':政策.工作区根}
        if 政策.附加可写根 is not None:
            政策参数['additionalWritableRoots']=list(政策.附加可写根)
        if 政策.会话号 is not None:
            政策参数['sessionId']=政策.会话号
        参数={'target':目标,'edit':编辑,'policy':政策参数}
        if 期望 is not None:
            参数['expected']=期望
        return 自身.调用('fs.edit',参数,编辑结果模式)
    def 调用(自身,方法,参数,模式):
        '成功返回经模式校验的结果。协议已经把 FS_* 收成文件系统类型，其余 SSH 失败收成读写失败'
        try:
            return 自身.所属上下文.ssh.请求(方法,参数,模式)
        except 文件系统错误:
            raise
        except ssh错误 as 错误:
            raise 读写失败(str(错误)) from 错误

default=ssh文件系统
