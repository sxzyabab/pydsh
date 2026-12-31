'''用户输入时机的校验，以及提醒记录的创建与更新'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.时间 import (
    瞬间工具,
    时区工具,
    定时规则,
    重复规则,
    规则语法错误,
    规则时区错误,
    规则密度错误,
    瞬间格式错误,
    日历格式错误,
    时区非法错误,
)
lazy from ...基础设施.通用工具 import 是否整值数
lazy from .异常 import (
    日程提示非法,
    日程规则非法,
    日程时区非法,
    日程不在未来,
    日程时间越界,
    日程频率过高,
)
lazy from .领域 import (
    最短固定间隔秒,
    标题上限,
    延迟提醒,
    绝对提醒,
    间隔提醒,
    每日提醒,
    每周提醒,
    定时提醒,
    重复提醒,
    延迟时机,
    绝对时机,
    间隔时机,
    每日时机,
    每周时机,
    定时时机,
    重复时机,
    提醒记录,
    载荷校验工具,
    时机字段工具,
    墙钟工具,
)

_选择器={
    'after':'after_seconds',
    'at':'at',
    'every':'every_seconds',
    'daily':'daily',
    'weekly':'weekly',
    'cron':'cron',
    'rrule':'rrule',
}
_未提供=sentinel('_未提供')


@数据类(frozen=True)
class 本地日历输入:
    '本地日历 at 输入：日期、时刻与时区，值校验在解析绝对时刻时完成'
    日期:object
    时间:object
    时区:object


@数据类(frozen=True)
class 任务补丁:
    '一次任务编辑的已解析补丁；缺席字段保留原值'
    标题:object=_未提供
    正文:object=_未提供
    时机:object=_未提供
    动作:object=_未提供
    目标:object=_未提供


class 时机输入工具:
    '把用户交来的时机规格校验成时机对象，并算出与已存记录可比较的键'
    @staticmethod
    def 解析(时机:object)->延迟时机|绝对时机|间隔时机|每日时机|每周时机|定时时机|重复时机:
        '把外部时机规格包成时机对象，并在这一步校验顶层与嵌套键集'
        if not 载荷校验工具.是对象(时机):
            raise 日程规则非法('时机必须恰好包含 kind 和对应的选择器。')
        种类=时机['kind'] if 'kind' in 时机 else None
        if not isinstance(种类,str) or 种类 not in _选择器:
            raise 日程规则非法('时机必须恰好包含 kind 和对应的选择器。')
        if not 载荷校验工具.恰好含键(时机,('kind',_选择器[种类])):
            raise 日程规则非法('时机必须恰好包含 kind 和对应的选择器。')
        if 种类=='after':
            return 延迟时机(时机['after_seconds'])
        if 种类=='at':
            值=时机['at']
            if isinstance(值,str):
                return 绝对时机(值)
            if not 载荷校验工具.是对象(值):
                raise 日程规则非法('at 必须是带显式偏移的字符串，或本地日历对象。')
            if not 载荷校验工具.恰好含键(值,('date','time','time_zone')):
                raise 日程规则非法('本地 at 必须恰好包含 date、time 和 time_zone。')
            return 绝对时机(本地日历输入(值['date'],值['time'],值['time_zone']))
        if 种类=='every':
            return 间隔时机(时机['every_seconds'])
        if 种类=='daily':
            每日=时机['daily']
            if (not 载荷校验工具.是对象(每日)
                    or not 载荷校验工具.恰好含键(每日,('time','time_zone'))
                    or not isinstance(每日['time'],str)):
                raise 日程规则非法(
                    'daily 必须恰好包含 time 和 time_zone，time 为 HH:mm:ss，可选 1 到 3 位小数。',
                )
            return 每日时机(每日['time'],每日['time_zone'])
        if 种类=='weekly':
            每周=时机['weekly']
            if (not 载荷校验工具.是对象(每周)
                    or not 载荷校验工具.恰好含键(每周,('time','time_zone','weekdays'))
                    or not isinstance(每周['time'],str)):
                raise 日程规则非法(
                    'weekly 必须恰好包含 time、time_zone 和 weekdays，'
                    +'time 为 HH:mm:ss，可选 1 到 3 位小数。',
                )
            return 每周时机(每周['time'],每周['time_zone'],每周['weekdays'])
        if 种类=='cron':
            定时=时机['cron']
            if (not 载荷校验工具.是对象(定时)
                    or not 载荷校验工具.恰好含键(定时,('expression','time_zone'))
                    or not isinstance(定时['expression'],str)):
                raise 日程规则非法(
                    'cron 必须恰好包含 expression 和 time_zone，expression 为五段 cron 表达式。',
                )
            return 定时时机(定时['expression'],定时['time_zone'])
        return 重复时机(时机['rrule'])

    @staticmethod
    def 要求标题(标题:object)->str:
        '创建和修改都要非空、已裁剪、不超上限'
        if not isinstance(标题,str) or len(标题.strip())==0:
            raise 日程提示非法('标题必填，裁剪后不能为空。')
        规范=标题.strip()
        if len(规范)>标题上限:
            raise 日程提示非法(f'标题至多 {标题上限} 个字符。')
        return 规范

    @staticmethod
    def 要求正文(正文:object)->str:
        '提示裁剪后不能为空'
        if not isinstance(正文,str) or len(正文.strip())==0:
            raise 日程提示非法('提示裁剪后不能为空。')
        return 正文.strip()

    @staticmethod
    def 未来瞬间(毫秒:object,现在:object)->str:
        '先看能不能写成四位年瞬间，再要求严格晚于现在'
        消息='预定时刻必须能表示成四位年份的 RFC 3339 UTC 瞬间。'
        if not 是否整值数(现在):
            raise 日程时间越界(消息)
        文本=瞬间工具.格式化四位年瞬间(毫秒)
        if not isinstance(文本,str):
            raise 日程时间越界(消息)
        if 毫秒<=现在:
            raise 日程不在未来('预定时刻必须严格在未来。')
        return 文本

    @staticmethod
    def 现在可表示(现在:object,消息:str):
        '创建墙钟或重复规则时，现在本身也必须是四位年瞬间'
        if not 瞬间工具.是否四位年瞬间(现在):
            raise 日程时间越界(消息)

    @staticmethod
    def 要求时区(值:object)->str:
        '不是字符串、或规范化失败，都是时区非法'
        if not isinstance(值,str):
            raise 日程时区非法('time_zone 必须是字符串。')
        try:
            return 时区工具.规范化时区(值)
        except 时区非法错误 as 错误:
            raise 日程时区非法('time_zone 必须是 UTC 或合法的 IANA 区域/位置名。') from 错误

    @staticmethod
    def 绝对时刻(时刻输入:object)->int:
        '字符串走偏移瞬间，对象走本地日历。重叠取较早的那一次由解析本地瞬间负责'
        if isinstance(时刻输入,str):
            try:
                return 瞬间工具.解析偏移瞬间(时刻输入)
            except 瞬间格式错误 as 错误:
                raise 日程规则非法(
                    'at 必须使用 YYYY-MM-DDTHH:mm:ss，可选 1 到 3 位小数秒，'
                    +'并带显式 Z 或数字偏移。',
                ) from 错误
        if not isinstance(时刻输入,本地日历输入):
            raise 日程规则非法('at 必须是带显式偏移的字符串，或本地日历对象。')
        if not isinstance(时刻输入.日期,str) or not isinstance(时刻输入.时间,str):
            raise 日程规则非法('本地 at 的 date 和 time 必须是字符串。')
        if not isinstance(时刻输入.时区,str):
            raise 日程时区非法('time_zone 必须是字符串。')
        try:
            日历=瞬间工具.解析本地日历(时刻输入.日期,时刻输入.时间)
        except 日历格式错误 as 错误:
            raise 日程规则非法('本地 at 的日期或时间不合法。') from 错误
        时区=时机输入工具.要求时区(时刻输入.时区)
        毫秒=瞬间工具.解析本地瞬间(日历,时区)
        if 毫秒 is None:
            raise 日程规则非法('所选时区里不存在这个本地 at 时间。')
        return 毫秒

    @staticmethod
    def 规范每日(每日时机输入:每日时机)->tuple:
        '先规范化时刻，再规范化时区'
        时间=时机字段工具.规范时刻(每日时机输入.时刻,'daily')
        return 时间,时机输入工具.要求时区(每日时机输入.时区)

    @staticmethod
    def 规范每周(每周时机输入:每周时机)->tuple:
        '时刻、时区、星期按这个顺序报错'
        时间=时机字段工具.规范时刻(每周时机输入.时刻,'weekly')
        时区=时机输入工具.要求时区(每周时机输入.时区)
        return 时间,时区,时机字段工具.规范星期(每周时机输入.星期)

    @staticmethod
    def 读取定时规则(表达式:str,时区:str)->定时规则:
        '语法、时区、密度分别对应三种输入错误'
        try:
            return 定时规则.解析(表达式,时区)
        except 规则语法错误 as 错误:
            文本=str(错误).strip()
            raise 日程规则非法(文本 if 文本 else 'cron 表达式不合法。') from 错误
        except 规则时区错误 as 错误:
            文本=str(错误).strip()
            raise 日程时区非法(文本 if 文本 else 'cron 时区不合法。') from 错误
        except 规则密度错误 as 错误:
            文本=str(错误).strip()
            raise 日程频率过高(文本 if 文本 else 'cron 过于密集。') from 错误

    @staticmethod
    def 规范定时(定时时机输入:定时时机)->tuple:
        '先规范表达式，再规范时区'
        表达式=时机输入工具.读取定时规则(定时时机输入.表达式,'UTC').表达式
        return 表达式,时机输入工具.要求时区(定时时机输入.时区)

    @staticmethod
    def 重复(文本:object,拒绝无效集合位置:bool)->重复规则:
        '语法、时区、密度映射到日程的三种输入错误。创建时才拒绝无效集合位置'
        try:
            return 重复规则.解析(文本,拒绝无效集合位置=拒绝无效集合位置)
        except 规则语法错误 as 错误:
            文本=str(错误).strip()
            raise 日程规则非法(文本 if 文本 else '重复规则语法不合法。') from 错误
        except 规则时区错误 as 错误:
            文本=str(错误).strip()
            raise 日程时区非法(文本 if 文本 else '重复规则的时区不合法。') from 错误
        except 规则密度错误 as 错误:
            文本=str(错误).strip()
            raise 日程频率过高(文本 if 文本 else '重复规则过于密集。') from 错误

    @staticmethod
    def 预定文本(预定:object)->str:
        '下次发生收字符串。工具若返回毫秒，再格式化；格式化失败是越界'
        if isinstance(预定,int) and not isinstance(预定,bool):
            预定=瞬间工具.格式化四位年瞬间(预定)
        if not isinstance(预定,str):
            raise 日程时间越界('下一次发生超出可表示范围。')
        return 预定

    @staticmethod
    def 输入比较键(时机:object)->tuple:
        '把输入时机收成可比较的规范化键'
        if isinstance(时机,延迟时机):
            return ('after',时机.延迟秒)
        if isinstance(时机,绝对时机):
            return ('at',时机输入工具.绝对时刻(时机.时刻))
        if isinstance(时机,间隔时机):
            return ('every',时机.间隔秒)
        if isinstance(时机,每日时机):
            时间,时区=时机输入工具.规范每日(时机)
            return ('daily',时间,时区)
        if isinstance(时机,每周时机):
            时间,时区,星期=时机输入工具.规范每周(时机)
            return ('weekly',时间,时区,tuple(星期))
        if isinstance(时机,定时时机):
            表达式,时区=时机输入工具.规范定时(时机)
            return ('cron',表达式,时区)
        return ('rrule',时机输入工具.重复(时机.规则,False).表达式)

    @staticmethod
    def 记录比较键(记录:提醒记录)->tuple:
        '把当前记录的时机收成与输入比较键同形的键'
        时机=记录.时机
        if isinstance(时机,(延迟时机,绝对时机)):
            return ('at',时机输入工具.绝对时刻(记录.预定时刻))
        if isinstance(时机,间隔时机):
            return ('every',时机.间隔秒)
        if isinstance(时机,每日时机):
            return ('daily',时机.时刻,时机.时区)
        if isinstance(时机,每周时机):
            return ('weekly',时机.时刻,时机.时区,tuple(时机.星期))
        if isinstance(时机,定时时机):
            return ('cron',时机.表达式,时机.时区)
        return ('rrule',时机.规则)


class 提醒编辑工具:
    '从已校验的时机创建提醒记录，以及把一次编辑补丁作用到记录上'
    @staticmethod
    def 创建(标识:str,标题:str,正文:str,时机:object,现在:int)->提醒记录:
        '校验七种时机，并算出严格晚于现在的第一个预定时刻'
        if isinstance(时机,延迟时机):
            正文=时机输入工具.要求正文(正文)
            延迟秒=时机.延迟秒
            if not 是否整值数(延迟秒) or 延迟秒<=0:
                raise 日程规则非法('after_seconds 必须是正整数。')
            标题=时机输入工具.要求标题(标题)
            return 延迟提醒(
                标识=标识,标题=标题,正文=正文,延迟秒=int(延迟秒),
                预定时刻=时机输入工具.未来瞬间(现在+int(延迟秒)*1000,现在),
            )
        if isinstance(时机,绝对时机):
            正文=时机输入工具.要求正文(正文)
            标题=时机输入工具.要求标题(标题)
            return 绝对提醒(
                标识=标识,标题=标题,正文=正文,
                预定时刻=时机输入工具.未来瞬间(时机输入工具.绝对时刻(时机.时刻),现在),
            )
        if isinstance(时机,间隔时机):
            正文=时机输入工具.要求正文(正文)
            间隔秒=时机.间隔秒
            if not 是否整值数(间隔秒):
                raise 日程规则非法('every_seconds 必须是整数。')
            if 间隔秒<最短固定间隔秒:
                raise 日程频率过高(f'every_seconds 必须至少为 {最短固定间隔秒}。')
            标题=时机输入工具.要求标题(标题)
            return 间隔提醒(
                标识=标识,标题=标题,正文=正文,间隔秒=int(间隔秒),
                预定时刻=时机输入工具.未来瞬间(现在+int(间隔秒)*1000,现在),
            )
        if isinstance(时机,每日时机):
            正文=时机输入工具.要求正文(正文)
            时间,时区=时机输入工具.规范每日(时机)
            时机输入工具.现在可表示(现在,'daily 的创建时刻必须是可表示的四位年份 UTC 瞬间。')
            预定=墙钟工具.下一次(时间,时区,现在,None,None)
            if 预定 is None:
                raise 日程时间越界('没有能表示成四位年份 UTC 瞬间的未来 daily 发生。')
            标题=时机输入工具.要求标题(标题)
            return 每日提醒(
                标识=标识,标题=标题,正文=正文,时刻=时间,时区名=时区,预定时刻=预定,
            )
        if isinstance(时机,每周时机):
            正文=时机输入工具.要求正文(正文)
            时间,时区,星期=时机输入工具.规范每周(时机)
            时机输入工具.现在可表示(现在,'weekly 的创建时刻必须是可表示的四位年份 UTC 瞬间。')
            预定=墙钟工具.下一次(时间,时区,现在,set(星期),None)
            if 预定 is None:
                raise 日程时间越界('没有能表示成四位年份 UTC 瞬间的未来 weekly 发生。')
            标题=时机输入工具.要求标题(标题)
            return 每周提醒(
                标识=标识,标题=标题,正文=正文,时刻=时间,时区名=时区,
                星期=tuple(星期),预定时刻=预定,
            )
        if isinstance(时机,定时时机):
            正文=时机输入工具.要求正文(正文)
            表达式,时区=时机输入工具.规范定时(时机)
            时机输入工具.现在可表示(现在,'cron 的创建时刻必须是可表示的四位年份 UTC 瞬间。')
            预定=时机输入工具.读取定时规则(表达式,时区).下次(现在)
            if 预定 is None:
                raise 日程时间越界('没有能表示成四位年份 UTC 瞬间的未来 cron 发生。')
            预定=时机输入工具.预定文本(预定)
            标题=时机输入工具.要求标题(标题)
            return 定时提醒(
                标识=标识,标题=标题,正文=正文,表达式=表达式,时区名=时区,预定时刻=预定,
            )
        标题=时机输入工具.要求标题(标题)
        正文=时机输入工具.要求正文(正文)
        准备=时机输入工具.重复(时机.规则,True)
        时机输入工具.现在可表示(现在,'重复规则的参照时刻超出可表示范围。')
        预定=准备.下次(现在)
        if 预定 is None:
            raise 日程不在未来('rrule 必须包含严格在未来的发生。')
        return 重复提醒(
            标识=标识,标题=标题,正文=正文,规则=准备.表达式,
            预定时刻=时机输入工具.预定文本(预定),
        )

    @staticmethod
    def 更新(当前:提醒记录,补丁:任务补丁,现在:int,恢复:bool)->提醒记录:
        '只改标题或正文时留下原来的预定时刻。时机变了，或要恢复，就重算下一次'
        if 补丁.标题 is not _未提供:
            标题=时机输入工具.要求标题(补丁.标题)
        else:
            标题=时机输入工具.要求标题(当前.标题)
        if 补丁.正文 is not _未提供:
            正文=时机输入工具.要求正文(补丁.正文)
        else:
            正文=当前.正文
        if not isinstance(正文,str) or len(正文.strip())==0:
            raise 日程提示非法('提示裁剪后不能为空。')
        正文=正文.strip()
        if 补丁.时机 is not _未提供:
            时机=补丁.时机
            变了=时机输入工具.输入比较键(时机)!=时机输入工具.记录比较键(当前)
        else:
            时机=None
            变了=False
        try:
            是重复=(isinstance(当前.时机,重复时机)
                and (时机 is None or isinstance(时机,重复时机)))
            if 是重复:
                if 时机 is not None and 变了:
                    准备=时机输入工具.重复(时机.规则,True)
                else:
                    准备=时机输入工具.重复(当前.时机.规则,False)
                if 变了 or 恢复:
                    时机输入工具.现在可表示(现在,'重复规则的参照时刻超出可表示范围。')
                    预定=准备.下次(现在)
                    if 预定 is None:
                        raise 日程不在未来('rrule 必须包含严格在未来的发生。')
                    return 重复提醒(
                        标识=当前.标识,标题=标题,正文=正文,规则=准备.表达式,
                        预定时刻=时机输入工具.预定文本(预定),
                    )
                return 当前 | {'标题':标题,'正文':正文,'规则':准备.表达式}
            if 变了 or 恢复:
                if 变了:
                    创建时机=时机
                else:
                    创建时机=提醒编辑工具.重建时机(当前)
                return 提醒编辑工具.创建(当前.标识,标题,正文,创建时机,现在)
        except 日程不在未来 as 错误:
            if 恢复 and not 变了:
                raise 日程不在未来('这个任务没有未来发生。恢复前请先设置未来的日程。') from 错误
            raise
        if 标题==当前.标题 and 正文==当前.正文:
            return 当前
        return 当前 | {'标题':标题,'正文':正文}

    @staticmethod
    def 重建时机(记录:提醒记录)->延迟时机|绝对时机|间隔时机|每日时机|每周时机|定时时机|重复时机:
        '恢复已结束任务时按当前时机重算，绝对时机用已提交的预定时刻'
        时机=记录.时机
        if isinstance(时机,(延迟时机,绝对时机)):
            return 绝对时机(记录.预定时刻)
        if isinstance(时机,间隔时机):
            return 间隔时机(时机.间隔秒)
        if isinstance(时机,每日时机):
            return 每日时机(时机.时刻,时机.时区)
        if isinstance(时机,每周时机):
            return 每周时机(时机.时刻,时机.时区,时机.星期)
        if isinstance(时机,定时时机):
            return 定时时机(时机.表达式,时机.时区)
        raise 日程规则非法('这个记录没有可重建的时机。')
