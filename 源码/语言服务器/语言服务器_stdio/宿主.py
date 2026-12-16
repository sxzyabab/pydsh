'通过文件系统缝读取工作区和查询源。工作区是解析后的目录，源是带字节上限的文件文本'
from ..语言服务器 import 语言服务器工作区错误,语言服务器源错误

def 收成错误消息(错误):
    '未知错误收成消息字符串'
    return str(错误)

def 规范化工作区(文件系统,工作区根,信号=None):
    """通过 ctx.fs 解析并校验一个工作区。
    工作区与信息是 dict
    """
    try:
        目标=文件系统.解析(工作区根,{})
    except BaseException as 错误:#对面缝的错误类型不归这里
        raise 语言服务器工作区错误('workspace root "'+str(工作区根)+'" cannot be resolved: '+收成错误消息(错误),错误)
    try:
        信息=文件系统.状态(目标)
    except BaseException as 错误:#stat 失败原样抛，类型仍由对面的缝决定
        raise 错误
    类型=信息['type'] if 信息 is not None and 'type' in 信息 else None
    if 类型!='directory':
        raise 语言服务器工作区错误('workspace root "'+str(工作区根)+'" is not a directory')
    进程路径=文件系统.进程路径(目标)
    文件网址=文件系统.文件网址(目标)
    return {'target':目标,'canonicalPath':进程路径,'fileUrl':文件网址}

def 读取宿主源(文件系统,文件路径,工作区,最大文档字节,信号=None):
    """通过 ctx.fs 解析、约束并读取一份带字节上限的查询源。
    本层拥有 LSP 特有的完整文档上限，而文件系统提供方拥有流式读取、普通文件检查与 UTF-8 校验。
    工作区是 dict
    """
    try:
        选项={'cwd':工作区['canonicalPath']}
        目标=文件系统.解析(文件路径,选项)
    except BaseException as 错误:#对面缝的错误类型不归这里
        raise 语言服务器源错误('source "'+str(文件路径)+'" cannot be resolved: '+收成错误消息(错误),错误)
    if 文件系统.包含(工作区['target'],目标) is False:
        raise 语言服务器源错误('源 "'+str(文件路径)+'" 解析到了工作区之外')
    块列表=[]
    字节=0
    #按 UTF-8 字节累计。超限的那一块不收下，读停后再按累计字节报错
    try:
        流=文件系统.流文本(目标)
        for 文本块 in 流:
            if isinstance(文本块,bytes):
                增量=len(文本块)
                文本=文本块.decode('utf-8')
            else:
                文本=文本块
                增量=len(文本.encode('utf-8'))
            字节+=增量
            if 字节>最大文档字节:
                break
            块列表.append(文本)
    except BaseException as 错误:#流的错误类型由对面的缝决定
        raise 语言服务器源错误('无法读取源 "'+str(文件路径)+'"：'+收成错误消息(错误),错误)
    if 字节>最大文档字节:
        raise 语言服务器源错误('source "'+str(文件路径)+'" exceeds the '+str(最大文档字节)+'-byte limit; reading stopped after '+str(字节)+' bytes')
    文件网址=文件系统.文件网址(目标)
    return {'fileUrl':文件网址,'text':''.join(块列表)}
