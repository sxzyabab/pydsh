'从会话日志折出时间线。坏记录留着原状态，分叉切断之前的报告不带过来'
from ...记录.记录 import 尝试
from ...记录.校验记录 import (
    校验导入记录,校验导入就绪,校验移除记录,校验批注记录,
    校验送达记录,校验回复记录)
from ...策略.策略 import 批注上限
from ...协作.控制 import 调和控制
from .状态 import _取代重叠,_目标还在
from .树 import _应用树


def _折叠导入(状态,记录):
    '整份导入先预备，就绪标记到了才公布'
    #就绪标记只公布同一调用的预备导入；普通导入先校验记录
    if 记录['type']=='plugin:timeline/import-ready':
        标记=尝试(校验导入就绪,记录['data'])
        if 标记 is None or 标记['sessionId']!=状态['sessionId']:
            return 状态
        if 状态['preparedImport'] is None or 状态['preparedImport']['callId']!=标记['callId']:
            return 状态
        数据=状态['preparedImport']
    else:
        数据=尝试(校验导入记录,记录['data'])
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
    #标了预备就先按住；就绪到达后才并进视图并清掉预备
    if 记录['type']=='plugin:timeline/import' and 数据.get('prepared') is True:
        下一=dict(状态)
        下一['preparedImport']=数据
        return 下一
    下一=_应用树(状态,数据,数据)
    视图=dict(下一['view'])
    视图['annotations']=list(下一['view']['annotations'])+list(数据['annotations'])
    下一['view']=视图
    if 记录['type']=='plugin:timeline/import-ready':
        下一['preparedImport']=None
    return 下一


def _折叠移除(状态,记录):
    '拿掉树和它的讨论。报告讨论留下'
    #记录对不上或这棵树已经不在就原样返回
    数据=尝试(校验移除记录,记录['data'])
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
    #当前树被拿掉时，改选同一位置或最后一棵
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
    #这棵树上的讨论一起拿掉，报告讨论留下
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


def _折叠批注(状态,记录):
    '新讨论还没有回复。控制请求进来时是 sending，并且还没有结局'
    数据=尝试(校验批注记录,记录['data'])
    if 数据 is None or 数据['sessionId']!=状态['sessionId']:
        return 状态
    批注=数据['annotation']
    if 批注['reply'] is not None:
        return 状态
    if 'control' in 批注:
        if 批注['control']['delivery']!='sending' or 批注['control']['outcome'] is not None:
            return 状态
    if not _目标还在(状态,批注['target']):
        return 状态
    if len(状态['view']['annotations'])>=批注上限:
        return 状态
    for 已有 in 状态['view']['annotations']:
        if 已有['id']==批注['id']:
            return 状态
    调和后=调和控制(批注,状态['view']['trees'],批注['createdAt'])
    批注表=[]
    for 项 in 状态['view']['annotations']:
        批注表.append(_取代重叠(项,调和后,状态['view']['trees']))
    批注表.append(调和后)
    视图=dict(状态['view'])
    视图['annotations']=批注表
    下一=dict(状态)
    下一['view']=视图
    return 下一


def _折叠送达(状态,记录):
    '只有还在 sending 的请求才能记下送达'
    数据=尝试(校验送达记录,记录['data'])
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


def _折叠回复(状态,记录):
    '一条讨论只能回复一次'
    数据=尝试(校验回复记录,记录['data'])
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
        批注表.append(调和控制(带回复,状态['view']['trees'],数据['createdAt']))
    视图=dict(状态['view'])
    视图['annotations']=批注表
    下一=dict(状态)
    下一['view']=视图
    return 下一
