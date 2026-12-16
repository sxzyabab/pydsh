'规则快照、可编辑时刻和宿主失败码。时区与墙钟全部在进程内解释'
import re
from dataclasses import dataclass as 数据类
from ....工具.时间 import 解析瞬间,本机时区名,本地时刻
from ....基础设施.通用工具 import 当前毫秒

__all__=['时刻快照','草稿时区','分区墙钟','时刻草稿','斜杠日期','秒精度','时刻错误']

回退时区='UTC'


@数据类(frozen=True)
class 时区来源:
    '草稿起算的时区，以及它是不是记录里存过的'
    时区:str
    已存:bool


def 时刻快照(记录):
    '只留持久规则字段，给比较并更新做期望记录'
    公共={
        'id':记录['id'],
        'title':记录['title'],
        'prompt':记录['prompt'],
        'scheduledAt':记录['scheduledAt'],
    }
    种类=记录['kind']
    if 种类=='at':
        return {**公共,'kind':种类}
    if 种类=='after':
        return {**公共,'kind':种类,'afterSeconds':记录['afterSeconds']}
    if 种类=='every':
        return {**公共,'kind':种类,'everySeconds':记录['everySeconds']}
    if 种类=='daily':
        return {**公共,'kind':种类,'time':记录['time'],'timeZone':记录['timeZone']}
    if 种类=='weekly':
        return {**公共,'kind':种类,'time':记录['time'],'timeZone':记录['timeZone'],'weekdays':list(记录['weekdays'])}
    if 种类=='cron':
        return {**公共,'kind':种类,'expression':记录['expression'],'timeZone':记录['timeZone']}
    raise ValueError('任务时刻记录不认识：'+repr(记录))


def 草稿时区(记录):
    '有存时区就用存的。单次和间隔从设备时区起'
    已存=记录['timeZone'] if 'timeZone' in 记录 else None
    if 已存 is None:
        区=本机时区名()
        if 区 is None or 区=='':
            区=回退时区
        return 时区来源(时区=区,已存=False)
    return 时区来源(时区=已存,已存=True)


def 分区墙钟(瞬间,时区):
    '瞬间在该时区的 YYYY-MM-DDTHH:MM:SS.mmm。解析不了就空串'
    毫秒=解析瞬间(瞬间)
    if 毫秒 is None:
        return ''
    try:
        时刻=本地时刻(毫秒,时区)
    except (OverflowError,OSError,ValueError):
        return ''
    return (
        时刻.strftime('%Y-%m-%dT%H:%M:%S.')
        +f'{时刻.microsecond//1000:03d}'
    )


def 时刻草稿(记录):
    '按规则种类填原生输入。不舍入秒和毫秒'
    草稿={'date':'','time':'','timeZone':'','seconds':'','expression':''}
    种类=记录['kind']
    if 种类=='at' or 种类=='after':
        时区=草稿时区(记录).时区
        墙钟=分区墙钟(记录['scheduledAt'],时区)
        return {**草稿,'date':墙钟[0:10],'time':墙钟[11:23],'timeZone':时区}
    if 种类=='every':
        return {**草稿,'seconds':str(记录['everySeconds'])}
    if 种类=='daily' or 种类=='weekly':
        return {**草稿,'time':记录['time'],'timeZone':记录['timeZone']}
    if 种类=='cron':
        return {**草稿,'expression':记录['expression'],'timeZone':记录['timeZone']}
    raise ValueError('任务时刻记录不认识：'+repr(记录))


def 斜杠日期(日期):
    '给行上看的斜杠日期。草稿本身仍是 ISO'
    return 日期.replace('-','/')


def 秒精度(时间):
    '显示到整秒。对不上时钟就原样返回'
    匹配=re.match(r'^(\d{2}):(\d{2})(?::(\d{2}))?',时间)
    if 匹配 is None:
        return 时间
    秒=匹配.group(3) if 匹配.group(3) is not None else '00'
    return 匹配.group(1)+':'+匹配.group(2)+':'+秒


def 时刻错误(代码):
    '宿主失败码对应的中文。保存路径会把其中三句换成规则页的说法'
    if 代码=='schedule_conflict':
        return '编辑期间任务已变化，草稿已保留。请在刷新后取消并重新打开编辑器，以修改最新规则'
    if 代码=='schedule_ended':
        return '已结束的任务为只读，无法修改时间'
    if 代码=='schedule_not_found':
        return '此任务当前不可用，草稿已保留。请取消以关闭编辑器'
    if 代码=='subagent_session':
        return '此会话属于子 agent，永远不会收到投递的提醒'
    if 代码=='invalid_time_zone':
        return '请输入有效的 IANA 时区，例如 Asia/Shanghai'
    if 代码=='not_future':
        return '请选择未来的日期和时间'
    if 代码=='frequency_too_high':
        return '请输入至少 1 分钟的间隔'
    if 代码 in ('invalid_prompt','invalid_selector','invalid_rule','time_out_of_range'):
        return '请输入有效的日期和时间，或检查时间字段'
    if 代码=='internal_error':
        return '无法确认时间修改是否已保存。草稿已保留，请在重试前检查任务'
    raise ValueError('任务时刻代码不认识：'+repr(代码))
