'''目标面板。只画当前目标'''
from ...绘制.宽度 import 折到宽度

__all__=['画']

阶段名={'active':'进行中','paused':'已暂停','blocked':'被阻塞','complete':'已完成'}

阶段样式={'active':('强调',),'paused':('警告',),'blocked':('错误',),'complete':('成功',)}

def 画(画布,区域,数据):
    '一行阶段，一段陈述'
    if not 数据.有服务:
        画布.写文本(区域.顶边,区域.左边,'没有 goals 服务',('次要',))
        return
    if 数据.视图 is None:
        画布.写文本(区域.顶边,区域.左边,'没有当前目标',('次要',))
        return
    视图=数据.视图
    阶段=视图['phase']
    画布.写文本(区域.顶边,区域.左边,'目标',('粗体',))
    画布.写文本(区域.顶边,区域.左边+5,阶段名.get(阶段,阶段),阶段样式.get(阶段,('次要',)))
    画布.写文本(区域.顶边,区域.左边+14,
        '轮次 '+str(视图['roundsStarted'])+'/'+str(视图['maxGoalRounds']),('次要',))
    行=区域.顶边+2
    for 段 in 折到宽度(str(视图['objective']),区域.宽度):
        if 行>=区域.顶边+区域.高度:
            break
        画布.写文本(行,区域.左边,段)
        行+=1
    if 'blockedReason' in 视图 and 区域.高度>3:
        阻塞=视图['blockedReason']
        文案=str(阻塞.get('message') or '') if isinstance(阻塞,dict) else str(阻塞 or '')
        画布.写文本(区域.顶边+区域.高度-1,区域.左边,文案,('错误',))
