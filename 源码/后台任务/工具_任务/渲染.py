'模型可见的注册表读取渲染：消费增量、[status: …] 行，以及工具模式暴露的公开任务投影'
from __future__ import annotations
from ..后台任务 import 任务投影

def 公开任务(任务:任务投影)->dict:
    '去掉所有权、偏移与上限。工具出口仍是模型线协议字典'
    if 任务.进度 is not None:
        细节=任务.进度
    elif 任务.细节 is not None:
        细节=任务.细节
    else:
        细节=None
    结果={
        'id':任务.标识,
        'kind':任务.种类,
        'label':任务.标签,
        'status':任务.状态名,
        'startedAt':任务.开始毫秒,
    }
    if 细节 is not None:
        结果['detail']=细节
    if 任务.结束毫秒 is not None:
        结果['finishedAt']=任务.结束毫秒
    return 结果

def 状态行(快照:dict)->str:
    '带可选细节的方括号状态行。快照是工具出口的公开任务字典'
    if 'detail' in 快照 and 快照['detail'] is not None:
        return '[status: '+str(快照['status'])+', '+str(快照['detail'])+']'
    return '[status: '+str(快照['status'])+']'

def 渲染模型增量(分块列表:object,有损:bool,溢出路径列表:object)->str:
    'stdout 与无标签分块按序，stderr 收进一段 [stderr]；log 分块不达模型'
    可见=[]
    for 分块 in 分块列表:
        if 分块.通道!='log':
            可见.append(分块)
    标准输出=''.join(分块.文本 for 分块 in 可见 if 分块.通道!='stderr')
    标准错误=''.join(分块.文本 for 分块 in 可见 if 分块.通道=='stderr')
    分隔='\n' if len(标准输出)>0 and (not 标准输出.endswith('\n')) else ''
    正文=标准输出+(分隔+'[stderr]\n'+标准错误 if len(标准错误)>0 else '')
    有缺口=有损
    if 有缺口 is not True:
        for 分块 in 可见:
            if 分块.缺口在前 is True:
                有缺口=True
                break
    if not 有缺口:
        return 正文
    路径文=', '.join(溢出路径列表) if len(溢出路径列表)>0 else '（不可用）'
    通知='[部分输出已从内存丢弃；完整输出：'+路径文+']'
    连接='\n' if len(正文)>0 and (not 正文.endswith('\n')) else ''
    return 正文+连接+通知

__all__=['公开任务','状态行','渲染模型增量']
