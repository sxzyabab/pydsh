'从会话日志折出时间线。坏记录留着原状态，分叉切断之前的报告不带过来'
from ...策略.策略 import 历史毫秒
from ...协作.控制 import 控制目标重叠


def _切断(状态,事件):
    '分叉切断丢掉还没结果、以及只被回答过的控制请求'
    留下=[]
    for 笔记 in 状态['view']['annotations']:
        控制=笔记.get('control')
        if 控制 is None:
            continue
        结局=控制.get('outcome')
        if 结局 is not None and 结局.get('status')!='answered':
            留下.append(笔记)
    视图=dict(状态['view'])
    视图['annotations']=留下
    下一=dict(状态)
    下一['calls']=[]
    下一['preparedImport']=None
    下一['awaitingSeed']=False
    序号=事件.get('seq')
    if isinstance(序号,int):
        下一['inherited']=序号
    下一['view']=视图
    return 下一


def _保留活动(活动,时刻,覆盖到,基底已存=False):
    '窗口外的工作并进 olderWorkMs。基底报告已经收下的那段不再重复计'
    起点=max(活动['start'],时刻-历史毫秒)
    更早=0 if 基底已存 else 活动['olderWorkMs']
    区间表=[]
    for 从,到 in 活动['ranges']:
        更早+=max(0,min(到,起点)-max(从,覆盖到))
        if 到>起点:
            区间表.append([max(从,起点),到])
    return {
        'start':起点,
        'olderWorkMs':更早,
        'ranges':区间表,
        'open':活动['open'],
    }


def _标记续作已通知(状态,事件):
    '收件箱里出现了续作消息，就把这次导入标成已经通知'
    数据=事件.get('data') if isinstance(事件.get('data'),dict) else None
    if 数据 is None or not isinstance(数据.get('inserted'),list) or len(数据['inserted'])==0:
        return 状态
    标识集=set()
    for 消息 in 数据['inserted']:
        if isinstance(消息,dict) and 'id' in 消息:
            标识集.add(消息['id'])
    有未通知=False
    for 调用 in 状态['calls']:
        续作=调用.get('continuation')
        if 续作 is not None and not 调用.get('notified') and 续作['id'] in 标识集:
            有未通知=True
            break
    if not 有未通知:
        return 状态
    调用表=[]
    for 调用 in 状态['calls']:
        续作=调用.get('continuation')
        if 续作 is not None and 续作['id'] in 标识集:
            下一=dict(调用)
            下一['notified']=True
            调用表.append(下一)
        else:
            调用表.append(调用)
    下一=dict(状态)
    下一['calls']=调用表
    return 下一


def _目标还在(状态,目标):
    '讨论只能挂在还在的报告、树或未退出的任务上'
    if 目标['kind']=='report':
        for 报告 in 状态['view']['reports']:
            if 报告['id']==目标['report']:
                return True
        return False
    for 树 in 状态['view']['trees']:
        if 树['id']!=目标['tree']:
            continue
        if 目标['kind']=='tree':
            return True
        for 任务 in 树['tasks']:
            if 任务['id']==目标['task'] and 任务['status']!='retired':
                return True
    return False


def _取代重叠(项,新批注,树表):
    '新的控制请求把还开着的重叠请求标成被取代'
    if 'control' not in 新批注 or 'control' not in 项:
        return 项
    结局=项['control']['outcome']
    if 结局 is not None and 结局['status']!='answered':
        return 项
    if not 控制目标重叠(项['target'],新批注['target'],树表):
        return 项
    控制=dict(项['control'])
    控制['outcome']={'status':'superseded','at':新批注['createdAt']}
    下一=dict(项)
    下一['control']=控制
    return 下一


def _取出视图(状态):
    '界面只看视图'
    return 状态['view']
