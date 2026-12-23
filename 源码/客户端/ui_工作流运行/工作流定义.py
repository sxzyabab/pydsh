'把 tool-workflow 事件折成一个持久的 workflow-run 聊天节点'
from __future__ import annotations
from .异常 import 工作流运行错误

__all__=['工作流运行定义']

def 匹配(事件:dict)->dict|None:
    'run-start 开节点，同一 runId 的后续事件更新'
    类型=事件['type']
    if 类型=='tool-workflow/run-start':
        return {'id':str(事件['data']['runId']),'role':'start'}
    if 类型=='tool-workflow/agent-start' or 类型=='tool-workflow/agent-end' or 类型=='tool-workflow/run-end':
        return {'id':str(事件['data']['runId']),'role':'update'}
    return None

def 起始(上下文:object,匹配结果:dict,读取:object=None)->dict:
    '开节点必须是 tool-workflow/run-start'
    事件=匹配结果['event']
    if 事件['type']!='tool-workflow/run-start':
        raise 工作流运行错误('workflow-run start requires tool-workflow/run-start')
    return {'name':事件['data']['name'],'members':[]}#还没有成员

def 更新(上下文:dict,匹配结果:dict)->dict:
    '未知类型保持原状态'
    事件=匹配结果['event']
    状态=上下文['state']
    类型=事件['type']
    #agent-start 追加成员；agent-end 按序号写结局；run-end 只补停止原因
    if 类型=='tool-workflow/agent-start':
        数据=事件['data']
        成员={'seq':数据['seq'],'label':数据['label'],'childId':数据['childId']}#不写 runId
        if 'phase' in 数据:#缺席的阶段字段不写进去
            成员['phase']=数据['phase']
        新状态=dict(状态)
        成员表=list(状态['members'])
        成员表.append(成员)
        新状态['members']=成员表
        return 新状态
    if 类型=='tool-workflow/agent-end':
        数据=事件['data']
        成员表=[]
        for 成员 in 状态['members']:
            if 成员['seq']==数据['seq']:
                副本=dict(成员)
                副本['outcome']=数据['outcome']
                成员表.append(副本)
            else:
                成员表.append(成员)
        新状态=dict(状态)
        新状态['members']=成员表
        return 新状态
    if 类型=='tool-workflow/run-end':
        新状态=dict(状态)
        新状态['stopReason']=事件['data']['stopReason']
        return 新状态
    return 状态

def 建视图节点(上下文:dict)->dict|None:
    '还没有起始就不发表。阶段按第一次出现的顺序分组'
    if 'start' not in 上下文 or 上下文['start'] is None:
        return None
    起始项=上下文['start']
    位置=起始项['location']
    状态=上下文['state']
    种类=位置['kind']
    if 种类!='step' and 种类!='turn':#普通关闭不能说明工作流已停
        放弃=False
    else:
        回合=位置['turn']
        结束=回合['end'] if 'end' in 回合 else None
        if 结束 is None:
            放弃=False
        else:
            原因种类=结束['data']['reason']['kind']
            放弃=原因种类=='interrupted' or 原因种类=='forked'#中断或分叉才算放弃
    中断=('stopReason' not in 状态) and 放弃#没有 run-end，且回合已被放弃
    #阶段按第一次出现分组；空阶段和缺席阶段不是同一个键
    阶段表={}
    for 成员 in 状态['members']:
        if 'phase' not in 成员:#缺席和空字符串是两种身份
            阶段=None
        else:
            阶段=成员['phase']
        if 阶段 is None:
            键='missing'
        else:#带长度，空字符串也留得住
            键=f'value:{len(阶段)}:{阶段}'
        if 键 not in 阶段表:
            阶段表[键]={'phase':阶段,'members':[]}
        if 'outcome' not in 成员:
            if 中断:
                展示='interrupted'
            else:
                展示='running'
        else:
            结局=成员['outcome']
            if 结局=='completed':
                展示='completed'
            elif 结局=='cancelled':
                展示='cancelled'
            elif 结局=='failed':
                展示='failed'
            else:#闭合集合之外原样留下
                展示=结局
        阶段表[键]['members'].append({
            'seq':成员['seq'],
            'label':成员['label'],
            'childId':成员['childId'],
            'status':展示,
        })
    阶段列表=[]
    for 键,组 in 阶段表.items():
        阶段列表.append({'key':键,'phase':组['phase'],'members':组['members']})
    if 'stopReason' not in 状态:
        if 中断:
            运行状态='interrupted'
        else:
            运行状态='running'
    else:
        原因=状态['stopReason']
        if 原因=='completed':
            运行状态='completed'
        elif 原因=='cancelled':
            运行状态='cancelled'
        elif 原因=='error':#错误显示为失败
            运行状态='failed'
        else:#闭合集合之外原样留下
            运行状态=原因
    数据={'name':状态['name'],'status':运行状态,'phases':阶段列表}
    return {
        'key':上下文['key'],
        'kind':'workflow-run',
        'id':上下文['id'],
        'target':'chat',
        'anchorSeq':起始项['event']['seq'],#锚在 run-start
        'location':位置,
        'visibility':'visible',
        'data':数据,
    }

工作流运行定义={
    'kind':'workflow-run',
    'target':'chat',
    'match':匹配,
    'start':起始,
    'update':更新,
    'buildViewNode':建视图节点,
}
