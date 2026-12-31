'''规则表单上的时刻草稿、时区起算与宿主失败码。时区与墙钟全部在进程内解释'''
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.时间 import 瞬间工具,时区工具,重复规则,时间错误
lazy from ..异常 import 日程错误
if 仅类型检查:
    from ..日程.日程格式 import 日程记录

__all__=['时区来源','时刻草稿','时刻文本工具','时刻失败码','回退时区']

回退时区='UTC'


@数据类(frozen=True)
class 时区来源:
    '草稿起算的时区，以及它是不是记录里存过的'
    时区:str
    已存:bool


@数据类(frozen=True)
class 时刻草稿:
    '''规则表单里的时刻输入。字段全为文本，空串表示这一种类用不到它。
    日期是 ISO 日期，时刻是 HH:MM:SS 或带毫秒的 HH:MM:SS.mmm，
    秒数是按秒计的间隔原文。'''
    日期:str=''
    时刻:str=''
    时区:str=''
    秒数:str=''
    表达式:str=''
    重复规则:str=''

    def 换日期(自身,日期:str)->时刻草稿:
        '改日期输入'
        return 时刻草稿(
            日期=日期,时刻=自身.时刻,时区=自身.时区,秒数=自身.秒数,
            表达式=自身.表达式,重复规则=自身.重复规则,
        )

    def 换时刻(自身,时刻:str)->时刻草稿:
        '改钟面输入'
        return 时刻草稿(
            日期=自身.日期,时刻=时刻,时区=自身.时区,秒数=自身.秒数,
            表达式=自身.表达式,重复规则=自身.重复规则,
        )

    def 换时区(自身,时区:str)->时刻草稿:
        '改时区输入'
        return 时刻草稿(
            日期=自身.日期,时刻=自身.时刻,时区=时区,秒数=自身.秒数,
            表达式=自身.表达式,重复规则=自身.重复规则,
        )

    def 换秒数(自身,秒数:str)->时刻草稿:
        '改间隔秒输入'
        return 时刻草稿(
            日期=自身.日期,时刻=自身.时刻,时区=自身.时区,秒数=秒数,
            表达式=自身.表达式,重复规则=自身.重复规则,
        )

    def 换表达式(自身,表达式:str)->时刻草稿:
        '改 cron 原文'
        return 时刻草稿(
            日期=自身.日期,时刻=自身.时刻,时区=自身.时区,秒数=自身.秒数,
            表达式=表达式,重复规则=自身.重复规则,
        )

    def 换重复规则(自身,重复规则文本:str)->时刻草稿:
        '改 rrule 原文'
        return 时刻草稿(
            日期=自身.日期,时刻=自身.时刻,时区=自身.时区,秒数=自身.秒数,
            表达式=自身.表达式,重复规则=重复规则文本,
        )

    @classmethod
    def 从记录(类,记录:日程记录)->时刻草稿:
        '按规则种类填原生输入。不舍入秒和毫秒'
        种类=记录.种类
        if 种类=='at' or 种类=='after':
            时区=类.起算时区(记录).时区
            墙钟=类.分区墙钟(记录.计划于,时区)
            return 类(日期=墙钟[0:10],时刻=墙钟[11:23],时区=时区)
        if 种类=='every':
            return 类(秒数=str(记录.间隔秒))
        if 种类=='daily' or 种类=='weekly':
            return 类(时刻=记录.时刻,时区=记录.时区)
        if 种类=='cron':
            return 类(表达式=记录.表达式,时区=记录.时区)
        if 种类=='rrule':
            return 类(重复规则=记录.重复规则)
        raise 日程错误('任务时刻记录不认识：'+记录.标识)

    def 成变更(自身,种类:str,星期:tuple)->dict:
        '按当前选择拼出要提交给宿主的时刻载荷'
        if 种类=='once':
            return {'kind':'at','at':{
                'date':自身.日期,
                'time':时刻文本工具.补秒(自身.时刻),
                'time_zone':自身.时区.strip(),
            }}
        if 种类=='every':
            return {'kind':'every','every_seconds':int(自身.秒数)}
        if 种类=='daily':
            return {'kind':'daily','daily':{
                'time':时刻文本工具.补秒(自身.时刻),
                'time_zone':自身.时区.strip(),
            }}
        if 种类=='cron':
            return {'kind':'cron','cron':{
                'expression':自身.表达式.strip(),
                'time_zone':自身.时区.strip(),
            }}
        if 种类=='rrule':
            return {'kind':'rrule','rrule':自身.重复规则.strip()}
        日=list(星期)
        return {'kind':'weekly','weekly':{
            'time':时刻文本工具.补秒(自身.时刻),
            'time_zone':自身.时区.strip(),
            'weekdays':日,
        }}

    @staticmethod
    def 起算时区(记录:日程记录)->时区来源:
        '有存时区就用存的。单次与间隔从设备时区起；rrule 用规则里带的时区'
        if 记录.种类=='rrule':
            try:
                时区=重复规则.解析(记录.重复规则).时区
            except 时间错误:
                时区=时区工具.本机时区名() or 回退时区
            return 时区来源(时区=时区,已存=True)
        已存=记录.时区
        if 已存 is None:
            区=时区工具.本机时区名()
            if 区 is None or 区=='':
                区=回退时区
            return 时区来源(时区=区,已存=False)
        return 时区来源(时区=已存,已存=True)

    @staticmethod
    def 分区墙钟(瞬间:str,时区:str)->str:
        '瞬间在该时区的 YYYY-MM-DDTHH:MM:SS.mmm。解析不了就空串'
        毫秒=瞬间工具.解析瞬间(瞬间)
        if 毫秒 is None:
            return ''
        try:
            时刻=时区工具.本地时刻(毫秒,时区)
        except (OverflowError,OSError,ValueError):
            return ''
        return 时刻.strftime('%Y-%m-%dT%H:%M:%S.')+f'{时刻.microsecond//1000:03d}'


class 时刻文本工具:
    '规则表单上日期与时刻的写法'

    @staticmethod
    def 斜杠日期(日期:str)->str:
        '给行上看的斜杠日期。草稿本身仍是 ISO'
        return 日期.replace('-','/')

    @staticmethod
    def 秒精度(时间:str)->str:
        '显示到整秒。对不上时钟就原样返回'
        匹配=re.match(r'^([0-9]{2}):([0-9]{2})(?::([0-9]{2}))?',时间,re.ASCII)
        if 匹配 is None:
            return 时间
        秒=匹配.group(3) if 匹配.group(3) is not None else '00'
        return 匹配.group(1)+':'+匹配.group(2)+':'+秒

    @staticmethod
    def 补秒(时间:str)->str:
        '只填了时分就补上秒'
        if isinstance(时间,str) and len(时间)==5:
            return 时间+':00'
        return 时间


失败码文本=frozendict({
    'schedule_conflict':'编辑期间任务已变化，草稿已保留。请在刷新后取消并重新打开编辑器，以修改最新规则',
    'schedule_ended':'已结束的任务为只读，无法修改时间',
    'schedule_not_found':'此任务当前不可用，草稿已保留。请取消以关闭编辑器',
    'subagent_session':'此会话属于子 agent，永远不会收到投递的提醒',
    'invalid_time_zone':'请输入有效的 IANA 时区，例如 Asia/Shanghai',
    'not_future':'请选择未来的日期和时间',
    'frequency_too_high':'请输入至少 1 分钟的间隔',
    'internal_error':'无法确认时间修改是否已保存。草稿已保留，请在重试前检查任务',
})
字段类失败码=('invalid_prompt','invalid_selector','invalid_rule','time_out_of_range')
页面短句=frozendict({
    'schedule_conflict':'任务在保存前已发生变化。当前显示已保存的规则，请重试',
    'schedule_not_found':'此任务当前不可用',
    'internal_error':'无法确认规则是否已更新。当前显示已保存的规则',
})


class 时刻失败码:
    '宿主失败码到中文提示，以及规则页上的短句'

    @staticmethod
    def 转中文(代码:str)->str:
        '保存路径的中文提示。不认识的码说明宿主契约变了'
        if 代码 in 失败码文本:
            return 失败码文本[代码]
        if 代码 in 字段类失败码:
            return '请输入有效的日期和时间，或检查时间字段'
        raise 日程错误('任务时刻代码不认识：'+代码)

    @staticmethod
    def 转页面文本(代码:str)->str:
        '规则页上的提示。冲突、已不可用与内部错误用短句'
        if 代码 in 页面短句:
            return 页面短句[代码]
        return 时刻失败码.转中文(代码)
