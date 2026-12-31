'任务或报告的详情正文'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import div,p
lazy from ..样式_时间线 import 样式模块
lazy from .ui_标记块 import 标记块视图
if 仅类型检查:
    from ..记录.校验任务 import 时间线任务
    from ..记录.校验报告 import 时间线报告

__all__=['详情正文视图']


class 详情正文视图:
    '任务与报告详情正文的界面构造'
    @staticmethod
    def 任务(任务:时间线任务,小数:int)->object:
        '说明、最近进展和详情'
        子节点=[]
        if 任务.说明:
            子节点.append(p({},任务.说明))
        if 任务.笔记:
            子节点.append(p({},'最近进展'+'：'+任务.笔记))
        子节点.append(div({'class':'timeline-task-metrics','data-dsh-css':样式模块},
            '完成步数'+' '+str(任务.完成[0])+'/'+str(任务.完成[1])))
        if 任务.详情:
            子节点.append(标记块视图.生成(任务.详情))
        return div({'class':'timeline-details','data-dsh-css':样式模块},*子节点)

    @staticmethod
    def 报告(报告:时间线报告)->object:
        '三段摘要：进展、待定、你可以做的事'
        return div({'class':'timeline-summary','data-dsh-css':样式模块},
            详情正文视图.段('进展',报告.摘要.进展),
            详情正文视图.段('待定事项',报告.摘要.待定),
            详情正文视图.段('你可以做的事',报告.摘要.用户动作),
            div({'class':'timeline-report-meta','data-dsh-css':样式模块},
                '层级'+' '+str(报告.层级)),)

    @staticmethod
    def 段(标题:str,条目:tuple|list)->object:
        '一组摘要句子。空组不画列表'
        子节点=[标题]
        if len(条目)==0:
            子节点.append(p({'class':'timeline-muted','data-dsh-css':样式模块},'未知'))
        else:
            for 句 in 条目:
                子节点.append(p({},句))
        return div({},*子节点)
