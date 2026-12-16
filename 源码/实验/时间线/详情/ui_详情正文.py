'任务或报告的详情正文'
from pywebbridge.元素 import div,p
from ..样式_时间线 import 样式模块
from .ui_标记块 import 标记块

__all__=['任务详情正文','报告详情正文']


def 任务详情正文(任务,小数):
    '说明、最近进展和详情'
    子节点=[]
    if 任务['description']:
        子节点.append(p({},任务['description']))
    if 任务['note']:
        子节点.append(p({},'最近进展'+'：'+任务['note']))
    子节点.append(div({'class':'timeline-task-metrics','data-dsh-css':样式模块},
        '完成步数'+' '+str(任务['done'][0])+'/'+str(任务['done'][1])))
    if 任务['details']:
        子节点.append(标记块(任务['details']))
    return div({'class':'timeline-details','data-dsh-css':样式模块},*子节点)


def 报告详情正文(报告):
    '三段摘要：进展、待定、你可以做的事'
    return div({'class':'timeline-summary','data-dsh-css':样式模块},
        _段('进展',报告['summary']['progress']),
        _段('待定事项',报告['summary']['uncertainties']),
        _段('你可以做的事',报告['summary']['userActions']),
        div({'class':'timeline-report-meta','data-dsh-css':样式模块},
            '层级'+' '+str(报告['level'])),)


def _段(标题,条目):
    '一组摘要句子。空组不画列表'
    子节点=[标题]
    if len(条目)==0:
        子节点.append(p({'class':'timeline-muted','data-dsh-css':样式模块},'未知'))
    else:
        for 句 in 条目:
            子节点.append(p({},句))
    return div({},*子节点)
