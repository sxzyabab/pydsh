'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
lazy from ..异常 import 时间线错误
lazy from ..任务.进度 import 任务进度工具
lazy from ..任务.优先级 import 任务优先级工具

__all__=['可读视图工具']


class 可读视图工具:
    '工具参数文本校验与给模型的可读树投影'
    @staticmethod
    def 参数文本(值:object,下限:int,上限:int,字段:str)->str:
        '工具参数去空白后的长度。失败时带上字段名'
        if not isinstance(值,str):
            raise 时间线错误(字段+'：必须是字符串')
        文本=值.strip()
        if len(文本)<下限 or len(文本)>上限:
            raise 时间线错误(字段+'：长度不在范围内')
        return 文本

    @staticmethod
    def 可读树(树:dict)->dict:
        '给模型的树用组进度替换叶子占位'
        度量=任务进度工具.度量全部(树['tasks'])
        优先级=任务优先级工具.有效优先级(树['tasks'])
        根=度量.获取(None)
        任务表=[]
        for 任务 in 树['tasks']:
            是组=any(
                子.父级==任务.标识 and 子.状态!='retired' for 子 in 树['tasks']
            )
            一项=度量.获取(任务.标识)
            行={
                'id':任务.标识,
                'parent':任务.父级,
                'title':任务.标题,
                'description':任务.说明,
                'note':任务.笔记,
                'details':任务.详情,
                'weight':任务.时间份额,
                'priority':任务.优先级,
                'effectivePriority':优先级.get(任务.标识),
                'kind':'group' if 是组 else 'leaf',
                'status':任务.状态 if 一项 is None else 一项.状态,
                'progress':(
                    (1 if 任务.状态=='done' else 任务.完成[0]/任务.完成[1])
                    if 一项 is None else 一项.进度
                ),
            }
            if not 是组:
                行['done']=[任务.完成[0],任务.完成[1]]
            任务表.append(行)
        return {
            'id':树['id'],
            'title':树['title'],
            'description':树['description'],
            'progress':None if 根 is None else 根.到摘要字典(),
            'tasks':任务表,
        }
