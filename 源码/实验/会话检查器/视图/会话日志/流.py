'一条活动或已落定助手流的块层级'
from __future__ import annotations
lazy from ..格式 import 检查器预览上限#折叠推理头的长度上限
lazy from .....基础设施.通用工具 import 重载运算符#运算符重载

class 助手日志流:
    '原始增量留在各自的块下面，折叠的推理头只留有限前缀'
    def __init__(自身,父行键:str):
        '父是稳定的助手事件行或活动尝试行'
        自身.父行键=父行键
        自身.块表={}#块下标到条目
        自身.计数=0

    def __len__(自身)->int:
        '全部已收块，包括折叠块里的子行'
        return 自身.计数

    @重载运算符('<<')
    def 追加(自身,增量块:dict)->dict:
        '加入一块原始增量，并更新对应块的展开状态。没有开始块的增量仍是助手的直接子行'
        下标=自身.计数
        自身.计数=下标+1
        行键=自身.父行键+'/chunk:'+str(下标)
        位置=下标
        记录行={'key':行键,'parent':自身.父行键,'depth':1}
        块头=None
        条目=None

        #块开始时记新头。推理块另留有界前缀
        if 增量块.get('type')=='block-start':
            条目={'row':dict(记录行),'offset':下标,'children':0}
            条目['row']['disclosure']='open'
            if 增量块.get('blockType')=='reasoning':
                条目['reasoningText']=''
            记录行=条目['row']
            自身.块表[增量块.get('index')]=条目
        else:
            #落到已有块时后移更晚的块，结束则把头合上
            if 'index' in 增量块:
                条目=自身.块表.get(增量块.get('index'))
            if 条目 is not None:
                位置=条目['offset']+1+条目['children']
                条目['children']=条目['children']+1
                记录行={'key':行键,'parent':条目['row']['key'],'depth':2}
                for 后续 in 自身.块表.values():
                    if 后续['offset']>条目['offset']:
                        后续['offset']=后续['offset']+1
                if 增量块.get('type')=='reasoning-delta' and 'reasoningText' in 条目:
                    条目['reasoningText']=(条目['reasoningText']+str(增量块.get('text') or ''))[:检查器预览上限]
                if 增量块.get('type')=='block-end':
                    合上=dict(条目['row'])
                    合上['disclosure']='closed'
                    条目['row']=合上
                    块头={'position':条目['offset'],'row':合上}
        结果={'key':行键,'index':下标,'position':位置,'row':记录行}
        if 块头 is not None:
            结果['header']=块头
        if 条目 is not None and 'reasoningText' in 条目:
            前缀=条目['reasoningText']
            摘要='blockType: reasoning' #折叠头的固定前缀
            if 前缀!='':
                摘要=摘要+' · '+前缀
            结果['collapsed']={'key':条目['row']['key'],'summary':摘要[:检查器预览上限]}
        return 结果
