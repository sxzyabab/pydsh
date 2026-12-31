'从会话日志折出时间线。坏记录留着原状态，分叉切断之前的报告不带过来'
from __future__ import annotations
lazy from ...记录.记录 import 记录工具
lazy from ...记录.校验任务 import 任务校验工具
lazy from ...记录.校验批注 import 时间线批注
lazy from ...记录.校验记录 import 记录校验工具
lazy from ...策略.策略 import 批注上限
lazy from ...协作.控制 import 控制工具
lazy from .状态 import 状态工具
lazy from .树 import 树折叠工具


class 批注折叠工具:
    '导入、移除、批注、送达与回复记录的投影折叠'
    @staticmethod
    def 折叠导入(状态:dict,记录:dict)->dict:
        '整份导入先预备，就绪标记到了才公布'
        if 记录['type']=='plugin:timeline/import-ready':
            标记=记录工具.尝试(记录校验工具.校验导入就绪,记录['data'])
            if 标记 is None or 标记['sessionId']!=状态['sessionId']:
                return 状态
            if 状态['preparedImport'] is None or 状态['preparedImport']['callId']!=标记['callId']:
                return 状态
            数据=状态['preparedImport']
        else:
            数据=记录工具.尝试(记录校验工具.校验导入记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        if len(状态['view']['annotations'])+len(数据['annotations'])>批注上限:
            return 状态
        已有={笔记['id'] for 笔记 in 状态['view']['annotations']}
        for 笔记 in 数据['annotations']:
            目标=笔记['target']
            任务在=False
            if 目标['kind']=='task':
                for 任务 in 数据['tree']['tasks']:
                    if 任务['id']==目标['task']:
                        任务在=True
                        break
            if (
                笔记['id'] in 已有 or 'control' in 笔记 or 目标['kind']=='report'
                or 目标['tree']!=数据['tree']['id']
                or (目标['kind']=='task' and not 任务在)
            ):
                return 状态
            已有.add(笔记['id'])
        if 记录['type']=='plugin:timeline/import' and 数据.get('prepared') is True:
            下一=dict(状态)
            下一['preparedImport']=数据
            return 下一
        下一=树折叠工具.应用树(状态,数据,数据)
        视图=dict(下一['view'])
        视图['annotations']=list(下一['view']['annotations'])+list(数据['annotations'])
        下一['view']=视图
        if 记录['type']=='plugin:timeline/import-ready':
            下一['preparedImport']=None
        return 下一

    @staticmethod
    def 折叠移除(状态:dict,记录:dict)->dict:
        '拿掉树和它的讨论。报告讨论留下'
        数据=记录工具.尝试(记录校验工具.校验移除记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        下标=-1
        位置=0
        for 树 in 状态['view']['trees']:
            if 树['id']==数据['treeId']:
                下标=位置
                break
            位置+=1
        if 下标<0:
            return 状态
        树表=[树 for 树 in 状态['view']['trees'] if 树['id']!=数据['treeId']]
        if 状态['view']['activeTreeId']==数据['treeId']:
            if 下标<len(树表):
                活动=树表[下标]['id']
            elif len(树表)>0:
                活动=树表[-1]['id']
            else:
                活动=None
        else:
            活动=状态['view']['activeTreeId']
        批注=[]
        for 笔记 in 状态['view']['annotations']:
            目标=笔记['target']
            if 目标['kind']=='report' or 目标['tree']!=数据['treeId']:
                批注.append(笔记)
        视图=dict(状态['view'])
        视图['trees']=树表
        视图['activeTreeId']=活动
        视图['annotations']=批注
        下一=dict(状态)
        下一['view']=视图
        return 下一

    @staticmethod
    def 折叠批注(状态:dict,记录:dict)->dict:
        '新讨论还没有回复。控制请求进来时是 sending，并且还没有结局'
        数据=记录工具.尝试(记录校验工具.校验批注记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        批注=数据['annotation']
        if 批注['reply'] is not None:
            return 状态
        if 'control' in 批注:
            if 批注['control']['delivery']!='sending' or 批注['control']['outcome'] is not None:
                return 状态
        if not 状态工具.目标还在(状态,批注['target']):
            return 状态
        if len(状态['view']['annotations'])>=批注上限:
            return 状态
        for 已有 in 状态['view']['annotations']:
            if 已有['id']==批注['id']:
                return 状态
        树表=任务校验工具.包装树表(状态['view']['trees'])
        调和后=控制工具.调和控制(时间线批注.从原始(批注),树表,批注['createdAt']).转字典()
        批注表=[]
        for 项 in 状态['view']['annotations']:
            批注表.append(状态工具.取代重叠(项,调和后,树表))
        批注表.append(调和后)
        视图=dict(状态['view'])
        视图['annotations']=批注表
        下一=dict(状态)
        下一['view']=视图
        return 下一

    @staticmethod
    def 折叠送达(状态:dict,记录:dict)->dict:
        '只有还在 sending 的请求才能记下送达'
        数据=记录工具.尝试(记录校验工具.校验送达记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        找到=None
        for 项 in 状态['view']['annotations']:
            if 项['id']==数据['id']:
                找到=项
                break
        if 找到 is None or 找到.get('control',{}).get('delivery')!='sending':
            return 状态
        批注表=[]
        for 项 in 状态['view']['annotations']:
            if 项['id']!=数据['id'] or 'control' not in 项:
                批注表.append(项)
                continue
            下一控制=dict(项['control'])
            下一控制['delivery']=数据['delivery']
            下一=dict(项)
            下一['control']=下一控制
            批注表.append(下一)
        视图=dict(状态['view'])
        视图['annotations']=批注表
        下一=dict(状态)
        下一['view']=视图
        return 下一

    @staticmethod
    def 折叠回复(状态:dict,记录:dict)->dict:
        '一条讨论只能回复一次'
        数据=记录工具.尝试(记录校验工具.校验回复记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        找到=None
        for 项 in 状态['view']['annotations']:
            if 项['id']==数据['id']:
                找到=项
                break
        if 找到 is None or 找到['reply'] is not None:
            return 状态
        批注表=[]
        for 项 in 状态['view']['annotations']:
            if 项['id']!=数据['id']:
                批注表.append(项)
                continue
            带回复=dict(项)
            带回复['reply']={'text':数据['text'],'createdAt':数据['createdAt']}
            if 'control' in 项:
                控制=dict(项['control'])
                if 控制['outcome'] is None:
                    控制['outcome']={'status':'answered','at':数据['createdAt']}
                带回复['control']=控制
            批注表.append(控制工具.调和控制(
                时间线批注.从原始(带回复),
                任务校验工具.包装树表(状态['view']['trees']),
                数据['createdAt'],
            ).转字典())
        视图=dict(状态['view'])
        视图['annotations']=批注表
        下一=dict(状态)
        下一['view']=视图
        return 下一
