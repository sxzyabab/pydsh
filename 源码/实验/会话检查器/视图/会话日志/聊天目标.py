'把日志坐标交给主对话去定位，不读另一个视图的模型'
from __future__ import annotations

def 会话日志聊天目标(日志锚:dict)->dict:
    '用原始事件和可选增量描述一条日志在对话里的位置'
    事件=日志锚['event']
    增量块=日志锚.get('chunk')#助手子行才有增量
    数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
    #布尔是 int 的子类，不能当成回合或步骤号
    回合=数据.get('turn') if isinstance(数据.get('turn'),(int,float)) and not isinstance(数据.get('turn'),bool) else None
    步骤号=数据.get('step') if isinstance(数据.get('step'),(int,float)) and not isinstance(数据.get('step'),bool) else None
    类型=事件.get('type')
    调用=None

    #按事件种类或增量块取出调用号
    if 类型=='tool/call':
        调用=事件.get('data',{}).get('callId')
    elif 类型=='tool/result':
        消息=事件.get('data',{}).get('message') if isinstance(事件.get('data'),dict) else None
        来源=消息.get('source') if isinstance(消息,dict) else None
        调用=来源.get('callId') if isinstance(来源,dict) else None
    elif isinstance(数据.get('subCallId'),str):
        调用=数据.get('subCallId')
    elif isinstance(增量块,dict) and 增量块.get('type')=='tool-call-delta':
        调用=增量块.get('id')
    elif isinstance(增量块,dict) and 增量块.get('type')=='block-end' and isinstance(增量块.get('block'),dict) and 增量块['block'].get('type')=='tool-call':
        调用=增量块['block'].get('id')
    根调用=数据.get('rootCallId') if isinstance(数据.get('rootCallId'),str) else 调用

    #有增量时，推理和文本分别对上分组部位
    部位=None
    if isinstance(增量块,dict):
        if 增量块.get('type')=='reasoning-delta':
            部位='reasoning'
        elif 增量块.get('type')=='text-delta':
            部位='response'
        else:
            块类型=None
            if 增量块.get('type')=='block-start':
                块类型=增量块.get('blockType')
            elif 增量块.get('type')=='block-end' and isinstance(增量块.get('block'),dict):
                块类型=增量块['block'].get('type')
            if 块类型=='reasoning':
                部位='reasoning'
            elif 块类型=='text':
                部位='response'
    目标={'anchorSeq':事件.get('seq')}
    if 类型 in ('assistant/message','assistant/attempt','assistant/live-chunk'):
        目标['nodeKind']='assistant-step'#对话里的助手步骤
    if 回合 is not None:
        目标['turn']=回合
    if 步骤号 is not None:
        目标['step']=步骤号
    if 调用 is not None:
        目标['callId']=调用
    if 根调用 is not None and 根调用!=调用:
        目标['rootCallId']=根调用
    if 部位 is not None:
        目标['groupPart']=部位
    return 目标
