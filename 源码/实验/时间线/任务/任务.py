'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from __future__ import annotations
lazy from dataclasses import replace as 替换
lazy from ..记录.校验任务 import 任务校验工具,时间线任务
lazy from ..异常 import 记录无效
lazy from .进度 import 任务进度工具

__all__=['任务图工具']


class 任务图工具:
    '整批任务补丁的原子应用、循环校验与派生组归并'
    @staticmethod
    def 补任务(先前:list|tuple,输入:list,时刻:int|float,上限:int,来源:str='edit')->list:
        '整批都合法才返回新任务表。未知父级、环和非法组不会改到输入'
        任务图工具.校验批次数量(输入,上限)
        补丁表=[]
        for 项 in 输入:
            补丁表.append(任务校验工具.校验补丁(项))
        任务表={}
        for 任务 in 先前:
            任务表[任务.标识]=任务
        见过=set()
        for 补丁 in 补丁表:
            任务图工具.校验补丁语义(补丁,见过)
            之前=任务表.get(补丁['id'])
            完成=任务图工具.获取完成(补丁,之前)
            if 完成[0]>完成[1]:
                raise 记录无效('已完成单位不能超过总单位')
            状态=任务图工具.推出状态(补丁,之前,完成)
            任务图工具.要求说明(补丁,之前,状态,来源)
            if 之前 is not None and 之前.状态=='retired' and 'status' not in 补丁:
                raise 记录无效('恢复任务必须显式给出状态')
            任务=时间线任务.从原始(任务校验工具.校验任务({
                'id':补丁['id'],
                'parent':补丁['parent'] if 'parent' in 补丁 else 任务图工具.原父(之前),
                'title':补丁['title'] if 'title' in 补丁 else 任务图工具.原标题(之前),
                'description':补丁.get('description',任务图工具.原说明(之前)),
                'status':状态,
                'done':[完成[1],完成[1]] if 状态=='done' else 完成,
                'timeShare':补丁.get('timeShare',任务图工具.原份额(之前)),
                'remaining':任务图工具.推出剩余(补丁,之前,状态),
                'mode':补丁.get('mode',任务图工具.原模式(之前)),
                'note':补丁.get('note',任务图工具.原笔记(之前)),
                'details':补丁.get('details',任务图工具.原详情(之前)),
                'priority':None if 之前 is None else 之前.优先级,
                'history':[] if 之前 is None else [修订.到字典() for 修订 in 之前.历史],
                'createdAt':时刻 if 之前 is None else 之前.创建时刻,
                'updatedAt':时刻,
            }))
            任务图工具.校验完成度与状态(状态,任务,补丁)
            任务表[任务.标识]=任务
        if len(任务表)>上限:
            raise 记录无效('每棵树最多 '+str(上限)+' 条任务')
        任务图工具.拒绝环(任务表)
        任务图工具.退休子树(任务表,补丁表,时刻)
        任务图工具.拒绝退休父级(任务表)
        任务图工具.派生组(任务表,补丁表)
        结果=list(任务表.values())
        度量=任务进度工具.度量全部(结果)
        改后=[]
        for 任务 in 结果:
            一项=度量.获取(任务.标识)
            if 一项 is None or 一项.状态==任务.状态:
                改后.append(任务)
            else:
                改后.append(替换(任务,状态=一项.状态))
        return 改后

    @staticmethod
    def 校验批次数量(输入:object,上限:int):
        '任务批次数量必须落在 1 到上限'
        if not isinstance(输入,list) or len(输入)<1 or len(输入)>上限:
            raise 记录无效('任务批次数量超出范围')

    @staticmethod
    def 校验补丁语义(补丁:dict,见过:set):
        'subtree 必须配合 retired，同批标识不能重复'
        if 补丁.get('subtree') is True and 补丁.get('status')!='retired':
            raise 记录无效('subtree 为真时必须把状态设为 retired，并写明原因')
        if 补丁['id'] in 见过:
            raise 记录无效('任务 '+补丁['id']+' 重复')
        见过.add(补丁['id'])

    @staticmethod
    def 校验完成度与状态(状态:str,任务:时间线任务,补丁:dict):
        '待开始不能有已完成单位，完成的任务不能留剩余工作'
        if 状态=='pending' and 任务.完成[0]!=0:
            raise 记录无效('待开始的任务不能有已完成单位')
        if 状态=='done' and 'remaining' in 补丁 and 补丁['remaining']!=0:
            raise 记录无效('已完成的任务没有剩余工作')

    @staticmethod
    def 获取完成(补丁:dict,之前:时间线任务|None)->list:
        '没写完成度就沿用旧值，新任务默认还没开始'
        if 'done' in 补丁:
            return list(补丁['done'])
        if 之前 is None:
            return [0,1]
        return [之前.完成[0],之前.完成[1]]

    @staticmethod
    def 推出状态(补丁:dict,之前:时间线任务|None,完成:list)->str:
        '显式状态优先。只改完成度时，满了算完成，有进展算进行中'
        if 'status' in 补丁:
            return 补丁['status']
        if 'done' not in 补丁:
            if 之前 is None:
                return 'pending'
            return 之前.状态
        if 完成[0]==完成[1]:
            return 'done'
        if 完成[0]>0:
            return 'active'
        return 'pending'

    @staticmethod
    def 要求说明(补丁:dict,之前:时间线任务|None,状态:str,来源:str):
        '改状态、完成度、父级、权重或剩余时，已有任务必须写说明'
        说明=补丁.get('note')
        有说明=isinstance(说明,str) and 说明.strip()!=''
        if 之前 is not None and (
            'status' in 补丁 or 'done' in 补丁 or 'parent' in 补丁
            or 'timeShare' in 补丁 or 'remaining' in 补丁
        ) and not 有说明:
            raise 记录无效('任务 '+补丁['id']+' 需要一条说明来解释这次更改')
        if 来源=='edit' and 状态 in ('blocked','paused','retired') and not 有说明:
            if 之前 is None or 之前.状态!=状态:
                raise 记录无效('任务 '+补丁['id']+' 需要原因')

    @staticmethod
    def 原父(之前:时间线任务|None)->object:
        '新任务默认在根上'
        if 之前 is None:
            return None
        return 之前.父级

    @staticmethod
    def 原标题(之前:时间线任务|None)->str|None:
        '更新必须已经有标题。新任务由校验拒绝空标题'
        if 之前 is None:
            return None
        return 之前.标题

    @staticmethod
    def 原说明(之前:时间线任务|None)->str:
        '没写就沿用，新任务用空串'
        if 之前 is None:
            return ''
        return 之前.说明

    @staticmethod
    def 原笔记(之前:时间线任务|None)->str:
        '没写就沿用，新任务用空串'
        if 之前 is None:
            return ''
        return 之前.笔记

    @staticmethod
    def 原详情(之前:时间线任务|None)->str:
        '没写就沿用，新任务用空串'
        if 之前 is None:
            return ''
        return 之前.详情

    @staticmethod
    def 原份额(之前:时间线任务|None)->object:
        '新任务权重默认 1'
        if 之前 is None:
            return 1
        return 之前.时间份额

    @staticmethod
    def 原模式(之前:时间线任务|None)->str:
        '新任务默认串行'
        if 之前 is None:
            return 'serial'
        return 之前.模式

    @staticmethod
    def 推出剩余(补丁:dict,之前:时间线任务|None,状态:str)->object:
        '完成的任务剩余是 0。没写就沿用，新任务未知'
        if 状态=='done':
            return 0
        if 'remaining' in 补丁:
            return 补丁['remaining']
        if 之前 is None:
            return None
        return 之前.剩余

    @staticmethod
    def 拒绝环(任务表:dict):
        '父链必须在这棵树里，并且不能绕回自己'
        for 任务 in 任务表.values():
            见过={任务.标识}
            父=任务.父级
            while 父 is not None:
                if 父 in 见过:
                    raise 记录无效('任务树里有环')
                见过.add(父)
                父=任务图工具.获取父级(任务表,父)

    @staticmethod
    def 获取父级(任务表:dict,标识:str)->object:
        '缺父级就是坏图'
        祖先=任务表.get(标识)
        if 祖先 is None:
            raise 记录无效('未知父级 '+标识)
        return 祖先.父级

    @staticmethod
    def 退休子树(任务表:dict,补丁表:list,时刻:int|float):
        'subtree 为真时，后代跟着退出计划'
        for 补丁 in 补丁表:
            if 补丁.get('status')!='retired' or not 补丁.get('subtree'):
                continue
            for 任务 in list(任务表.values()):
                父=任务.父级
                while 父 is not None:
                    if 父==补丁['id']:
                        任务表[任务.标识]=替换(任务,状态='retired',更新时刻=时刻)
                        break
                    祖先=任务表.get(父)
                    父=None if 祖先 is None else 祖先.父级

    @staticmethod
    def 拒绝退休父级(任务表:dict):
        '还在计划里的任务不能挂在已退出的父级下面'
        for 任务 in 任务表.values():
            if 任务.状态=='retired' or 任务.父级 is None:
                continue
            父=任务表.get(任务.父级)
            if 父 is not None and 父.状态=='retired':
                raise 记录无效('请把整支退出计划，或先把子任务移走')

    @staticmethod
    def 派生组(任务表:dict,补丁表:list):
        '有未退出子任务的组，进度和状态只能从叶子来'
        for 任务 in list(任务表.values()):
            if 任务.状态=='retired':
                continue
            有子=False
            for 子 in 任务表.values():
                if 子.父级==任务.标识 and 子.状态!='retired':
                    有子=True
                    break
            if not 有子:
                continue
            补丁=None
            for 项 in 补丁表:
                if 项['id']==任务.标识:
                    补丁=项
                    break
            if 补丁 is not None and (
                'done' in 补丁 or 'remaining' in 补丁 or 'status' in 补丁
            ):
                raise 记录无效(
                    '组 '+任务.标识+' 的进度和状态来自子任务。'
                    '请保留这个组，只改它的叶子。'
                )
            任务表[任务.标识]=替换(任务表[任务.标识],完成=(0,1),剩余=None)
