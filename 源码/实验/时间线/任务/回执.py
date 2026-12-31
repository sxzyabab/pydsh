'一次任务批次的进度卡片。不读对话历史，也不读模型输出'
from __future__ import annotations
lazy from .进度 import 任务进度工具

__all__=['任务回执工具']


class 任务回执工具:
    '一次任务批次变化生成给对话卡片的回执'
    @staticmethod
    def 生成回执(树:dict,任务表:list,补丁表:list,时刻:object)->dict|None:
        '没有语义变化就没有卡片'
        之前={任务.标识:任务 for 任务 in 树['tasks']}
        改过={补丁['id'] for 补丁 in 补丁表}
        变化=[]
        for 任务 in 任务表:
            旧=之前.get(任务.标识)
            退休了=任务.状态=='retired' and (旧 is None or 旧.状态!='retired')
            if 任务.标识 not in 改过 and not 退休了:
                continue
            if 旧 is not None and (
                任务.父级==旧.父级 and 任务.标题==旧.标题 and 任务.说明==旧.说明
                and 任务.状态==旧.状态 and 任务.完成==旧.完成
                and 任务.时间份额==旧.时间份额 and 任务.剩余==旧.剩余
                and 任务.模式==旧.模式 and 任务.笔记==旧.笔记 and 任务.详情==旧.详情
            ):
                continue
            变化.append(任务)
        if len(变化)==0:
            return None
        旧度量=任务进度工具.度量全部(树['tasks'])
        新度量=任务进度工具.度量全部(任务表)
        父=变化[0].父级
        同一父=父 is not None and all(任务.父级==父 for 任务 in 变化)
        分支=None
        if 同一父:
            for 任务 in 任务表:
                if 任务.标识==父:
                    分支=任务.标题
                    break
        行表=[]
        for 任务 in 变化[:6]:
            度量=新度量.获取(任务.标识)
            if 任务.状态=='retired':
                状态='retired'
            elif 度量 is None:
                状态=任务.状态
            else:
                状态=度量.状态
            旧项=旧度量.获取(任务.标识)
            之后=新度量.获取(任务.标识)
            行表.append({
                'id':任务.标识,
                'title':任务.标题,
                'note':任务.笔记 if 任务.笔记!='' else 任务.说明,
                'status':状态,
                'before':0 if 旧项 is None else 旧项.进度,
                'after':(
                    任务.完成[0]/任务.完成[1] if 之后 is None else 之后.进度
                ),
            })
        旧根=旧度量.获取(None)
        新根=新度量.获取(None)
        上次=树['lastTaskUpdate'] if 'lastTaskUpdate' in 树 else None
        return {
            'version':1,
            'tree':树['id'],
            'title':树['title'],
            'branch':分支,
            'at':时刻,
            'previousAt':上次,
            'before':0 if 旧根 is None else 旧根.进度,
            'after':0 if 新根 is None else 新根.进度,
            'total':len(变化),
            'tasks':行表,
        }
