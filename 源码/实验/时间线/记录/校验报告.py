'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
from ..异常 import 记录无效
from .记录 import (
    _对象,_句子表,_数,_非负数,_非负整数,_整数范围,_必须文本)
from .校验任务 import 校验报告标识,校验时间戳

__all__=['校验摘要','校验活动','校验报告']


def 校验摘要(值):
    '回放旧报告用：uncertainties 与 userActions 各留五条，比新报告的写作规则宽'
    数据=_对象(值,['progress','uncertainties','userActions'])
    return {
        'progress':_句子表(数据['progress'],1,4),
        'uncertainties':_句子表(数据['uncertainties'],0,5),
        'userActions':_句子表(数据['userActions'],0,5),
    }


def 校验活动(值):
    '只留在宿主上的轮次时间，给报告生成用'
    数据=_对象(值,['start','olderWorkMs','ranges','open'])
    区间表=[]
    if not isinstance(数据['ranges'],list):
        raise 记录无效('活动区间必须是列表')
    for 项 in 数据['ranges']:
        区间表.append(_区间(项))
    开放=数据['open']
    if 开放 is not None:
        开放=_数(开放)
    return {
        'start':_数(数据['start']),
        'olderWorkMs':_非负数(数据['olderWorkMs']),
        'ranges':区间表,
        'open':开放,
    }


def 校验报告(值):
    '一份区间报告或汇总报告'
    #起止、子报告和来源先定下来
    数据=_对象(值,[
        'id','level','start','end','policy','children','source','toolCount',
        'covered','contextSeq','summary',
    ],可选=('createdAt','workMs','ranges'))
    起点=校验时间戳(数据['start'])
    终点=校验时间戳(数据['end'])
    子项=[]
    if not isinstance(数据['children'],list):
        raise 记录无效('子报告必须是列表')
    for 项 in 数据['children']:
        子项.append(校验报告标识(项))
    来源=数据['source']
    if 来源!='model' and 来源!='no-activity':
        raise 记录无效('报告来源不合法')
    #工作区间必须落在这份报告的起止之内
    区间=None
    if 'ranges' in 数据 and 数据['ranges'] is not None:
        区间=[]
        if not isinstance(数据['ranges'],list):
            raise 记录无效('报告区间必须是列表')
        for 项 in 数据['ranges']:
            一段=_区间(项)
            if 一段[0]<起点 or 一段[1]>终点:
                raise 记录无效('工作区间必须落在报告覆盖之内')
            区间.append(一段)
    #层级、用量和摘要收成结果，创建时刻和工时有才附上
    层级=_整数范围(数据['level'],0,4)
    结果={
        'id':校验报告标识(数据['id']),
        'level':层级,
        'start':起点,
        'end':终点,
        'policy':_必须文本(数据['policy']),
        'children':子项,
        'source':来源,
        'toolCount':_非负整数(数据['toolCount']),
        'covered':_非负整数(数据['covered']),
        'contextSeq':_非负整数(数据['contextSeq']),
        'summary':校验摘要(数据['summary']),
    }
    if 'createdAt' in 数据 and 数据['createdAt'] is not None:
        结果['createdAt']=校验时间戳(数据['createdAt'])
    if 'workMs' in 数据 and 数据['workMs'] is not None:
        结果['workMs']=_非负数(数据['workMs'])
    if 区间 is not None:
        结果['ranges']=区间
    return 结果


def _区间(值):
    '起点早于终点'
    if not isinstance(值,(list,tuple)) or len(值)!=2:
        raise 记录无效('区间必须是两个数')
    起点=_数(值[0])
    终点=_数(值[1])
    if 终点<=起点:
        raise 记录无效('区间终点必须晚于起点')
    return [起点,终点]
