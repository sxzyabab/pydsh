from __future__ import annotations

__all__=['回合触发来源']#仅中文公开名

回合触发图标=(
    'agent','github','goal','job','plugin',
    'request','schedule','subagent','team','webhook',
)#上游唤醒来源对应的图标名


class 回合触发来源:
    '唤醒来源收成标题与图标名'
    @staticmethod
    def 记录对象(值:object)->dict:
        '不是记录时给空表。节点来自线协议，只在这里收窄'
        if type(值) is dict:
            return 值
        return {}

    @staticmethod
    def 字段串(源:dict,键:str)->str:
        '键缺席或不是字符串时给空串'
        if 键 not in 源:
            return ''
        值=源[键]
        if type(值) is not str:
            return ''
        return 值

    @staticmethod
    def 回合触发详情(节点:dict)->dict:
        '''用唤醒来源描述这一轮为什么开始。
        节点是线协议里的 dict，source 缺席或畸形时按执行请求处理。
        图标名取自 回合触发图标，界面按它查图标表。
        '''
        源=回合触发来源.记录对象(节点['source'] if 'source' in 节点 else None)
        种=回合触发来源.字段串(源,'kind')
        标题='收到执行请求'
        图标='request'

        #kind 对上才改标题和图标
        if 种=='goal':
            标题='继续执行目标'
            图标='goal'
        elif 种=='agent-message':
            标题='收到任务消息'
            图标='agent'
        elif 种=='team-message':
            标题='收到团队消息'
            图标='team'
        elif 种=='subagent-settled':
            标题='子任务状态更新'
            图标='subagent'
        elif 种=='webhook':
            是github=回合触发来源.字段串(源,'provider')=='github'
            标题='收到 GitHub 事件' if 是github else '收到外部事件'
            图标='github' if 是github else 'webhook'
        elif 种=='schedule':
            标题='自动化任务'
            图标='schedule'
        elif 种=='tool-jobs':
            标题='后台任务状态更新'
            图标='job'
        elif 种=='cordis-host-runner':
            标题='插件状态更新'
            图标='plugin'
        return {'title':标题,'icon':图标}
