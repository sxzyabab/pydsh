'模型可见的注册表读取渲染：消费增量、[status: …] 行，以及工具模式暴露的公开任务投影'
from __future__ import annotations
lazy from ..后台任务 import 任务投影

class 任务渲染工具:
    '把任务投影收成模型可见的公开任务和状态行'

    @staticmethod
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

    @staticmethod
    def 状态行(快照:dict)->str:
        '带可选细节的方括号状态行。快照是工具出口的公开任务字典'
        if 'detail' in 快照 and 快照['detail'] is not None:
            return '[status: '+str(快照['status'])+', '+str(快照['detail'])+']'
        return '[status: '+str(快照['status'])+']'

__all__=['任务渲染工具']
