'从会话日志折出时间线。坏记录留着原状态，分叉切断之前的报告不带过来'
from __future__ import annotations
lazy from dataclasses import replace as 替换
lazy from ...记录.记录 import 记录工具
lazy from ...记录.校验任务 import 任务校验工具
lazy from ...记录.校验批注 import 时间线批注
lazy from ...记录.校验记录 import 记录校验工具
lazy from ...任务.历史 import 任务历史工具
lazy from ...策略.策略 import 历史毫秒,分钟毫秒
lazy from ...协作.控制 import 控制工具
lazy from .状态 import 状态工具


class 树折叠工具:
    '优先级、树、选择、报告与失败记录的投影折叠'
    @staticmethod
    def 折叠优先级(状态:dict,记录:dict)->dict:
        '已退出计划的任务不再改优先级'
        数据=记录工具.尝试(记录校验工具.校验优先级记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        树=None
        for 项 in 状态['view']['trees']:
            if 项['id']==数据['treeId']:
                树=项
                break
        任务=None
        if 树 is not None:
            for 项 in 任务校验工具.包装任务表(树['tasks']):
                if 项.标识==数据['taskId']:
                    任务=项
                    break
        if 树 is None or 任务 is None or 任务.状态=='retired':
            return 状态
        树表=[]
        for 项 in 状态['view']['trees']:
            if 项['id']!=树['id']:
                树表.append(项)
                continue
            先前=任务校验工具.包装任务表(项['tasks'])
            任务表=[]
            for 一条 in 先前:
                if 一条.标识!=任务.标识:
                    任务表.append(一条)
                    continue
                任务表.append(替换(一条,优先级=数据['priority'],更新时刻=数据['createdAt']))
            下一树=dict(项)
            下一树['tasks']=任务校验工具.任务表转字典(
                任务历史工具.记录任务历史(先前,任务表,数据['createdAt']))
            树表.append(下一树)
        视图=dict(状态['view'])
        视图['trees']=树表
        下一=dict(状态)
        下一['view']=视图
        return 下一

    @staticmethod
    def 折叠树(状态:dict,记录:dict)->dict:
        '工具写下的树。导入走另一条，避免重复记历史'
        数据=记录工具.尝试(记录校验工具.校验树记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        return 树折叠工具.应用树(状态,数据,None)

    @staticmethod
    def 折叠选择(状态:dict,记录:dict)->dict:
        '只能选已经在视图里的树'
        数据=记录工具.尝试(记录校验工具.校验选择记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        在=False
        for 树 in 状态['view']['trees']:
            if 树['id']==数据['treeId']:
                在=True
                break
        if not 在:
            return 状态
        调用=[项 for 项 in 状态['calls'] if 项['id']!=数据['callId']]
        调用.append({'id':数据['callId'],'tree':数据['treeId']})
        视图=dict(状态['view'])
        视图['activeTreeId']=数据['treeId']
        下一=dict(状态)
        下一['calls']=调用[-64:]
        下一['view']=视图
        return 下一

    @staticmethod
    def 折叠报告(状态:dict,记录:dict)->dict:
        '只保留历史窗口里的报告，并丢掉指向已经滚出去的报告讨论'
        数据=记录工具.尝试(记录校验工具.校验报告记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        报告=数据['report']
        if 报告['end']<报告['start']:
            return 状态
        最新结束=max(状态['lastReportEnd'],报告['end'])
        截止=最新结束-历史毫秒
        if 报告['level']==0:
            上次结束=最新结束
        else:
            上次结束=状态['lastReportEnd']
        上限=5*((历史毫秒+分钟毫秒-1)//分钟毫秒)
        先前=状态['view']['reports']
        报告表=[]
        for 项 in 先前:
            if 项['id']!=报告['id'] and 项['end']>=截止:
                报告表.append(项)
        报告表.append(报告)
        if len(报告表)>上限:
            报告表=报告表[len(报告表)-上限:]
        批注=状态['view']['annotations']
        标识集=None
        if len(报告表)<=len(先前) and any(笔记['target']['kind']=='report' for 笔记 in 批注):
            标识集={项['id'] for 项 in 报告表}
        if 报告['level']==0:
            已覆盖=max(状态['covered'],min(状态['toolCount'],报告['covered']))
        else:
            已覆盖=状态['covered']
        基底已存=报告['level']==0 and 报告['end']>=状态['activity']['start']
        if 标识集 is None:
            留下=批注
        else:
            留下=[]
            for 笔记 in 批注:
                目标=笔记['target']
                if 目标['kind']!='report' or 目标['report'] in 标识集:
                    留下.append(笔记)
        视图=dict(状态['view'])
        视图['error']=None
        视图['reports']=报告表
        视图['annotations']=留下
        下一=dict(状态)
        下一['covered']=已覆盖
        下一['lastReportEnd']=上次结束
        下一['activity']=状态工具.保留活动(状态['activity'],最新结束,上次结束,基底已存)
        下一['view']=视图
        return 下一

    @staticmethod
    def 折叠失败(状态:dict,记录:dict)->dict:
        '失败说明留在视图上，成功的报告会清掉它'
        数据=记录工具.尝试(记录校验工具.校验失败记录,记录['data'])
        if 数据 is None or 数据['sessionId']!=状态['sessionId']:
            return 状态
        视图=dict(状态['view'])
        视图['error']=数据['message']
        下一=dict(状态)
        下一['view']=视图
        return 下一

    @staticmethod
    def 应用树(状态:dict,数据:dict,导入:dict|None)->dict:
        '选中这棵树，并按新的叶子状态调和还挂着的控制请求'
        之前=None
        for 树 in 状态['view']['trees']:
            if 树['id']==数据['tree']['id']:
                之前=树
                break
        时刻=数据['tree']['createdAt']
        for 任务 in 数据['tree']['tasks']:
            if 任务['updatedAt']>时刻:
                时刻=任务['updatedAt']
        if 导入 is None:
            树=dict(数据['tree'])
            树['tasks']=任务校验工具.任务表转字典(任务历史工具.记录任务历史(
                [] if 之前 is None else 任务校验工具.包装任务表(之前['tasks']),
                任务校验工具.包装任务表(数据['tree']['tasks']),
                时刻,
            ))
        else:
            树=数据['tree'] if 之前 is None else 之前
        if 之前 is None:
            树表=list(状态['view']['trees'])+[树]
        else:
            树表=[]
            for 项 in 状态['view']['trees']:
                树表.append(树 if 项['id']==树['id'] else 项)
        调用=[项 for 项 in 状态['calls'] if 项['id']!=数据['callId']]
        一条={'id':数据['callId'],'tree':数据['tree']['id']}
        if 'receipt' in 数据:
            一条['receipt']=数据['receipt']
        if 导入 is not None and 导入.get('continuation') is not None:
            一条['continuation']=导入['continuation']
        调用.append(一条)
        批注表=[]
        for 项 in 状态['view']['annotations']:
            目标=项['target']
            if 目标['kind']!='report' and 目标['tree']==数据['tree']['id']:
                批注表.append(控制工具.调和控制(
                    时间线批注.从原始(项),任务校验工具.包装树表(树表),时刻,
                ).转字典())
            else:
                批注表.append(项)
        视图=dict(状态['view'])
        视图['activeTreeId']=数据['tree']['id']
        视图['trees']=树表
        视图['annotations']=批注表
        下一=dict(状态)
        下一['calls']=调用[-64:]
        下一['view']=视图
        return 下一
