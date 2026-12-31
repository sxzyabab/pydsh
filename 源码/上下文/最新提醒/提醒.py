'模型可见的提醒行：八种语言的星期名与语言自称、区域标签到语言的选择、按瞬间渲染一行'
from __future__ import annotations
lazy from datetime import datetime as 日期时间,timezone as 时区类,timedelta as 时间差
lazy from zoneinfo import ZoneInfo as 区时,ZoneInfoNotFoundError as 时区未找到
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import 最新提醒错误

################################ 固定词与词汇表 ################################
平台名='Web'#上游对自家移动端写 App，其余客户端一律 Web；本仓客户端只有 Web
纪元起点=日期时间(1970,1,1,tzinfo=时区类.utc)#纪元毫秒加时间差，不经过浮点
#键是语言子标签，值的第一项是语言自称，第二项是从周一到周日的星期名，下标取 datetime.weekday()
星期词汇表=frozendict({
    'zh':('中文',('星期一','星期二','星期三','星期四','星期五','星期六','星期日')),
    'en':('English',('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')),
    'ja':('日本語',('月曜日','火曜日','水曜日','木曜日','金曜日','土曜日','日曜日')),
    'es':('español',('Lunes','Martes','Miércoles','Jueves','Viernes','Sábado','Domingo')),
    'fr':('français',('Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche')),
    'de':('Deutsch',('Montag','Dienstag','Mittwoch','Donnerstag','Freitag','Samstag','Sonntag')),
    'ru':('русский',('Понедельник','Вторник','Среда','Четверг','Пятница','Суббота','Воскресенье')),
    'pt':('português',
        ('Segunda-feira','Terça-feira','Quarta-feira','Quinta-feira','Sexta-feira','Sábado','Domingo')),
})

################################ 语言与时区的解析 ################################
def 由区域标签得语言(标签:str|None)->str:
    '区域标签的语言子标签对应的提醒语言；系统不给区域，或八种里没有时是英文'
    if 标签 is None:
        return 'en'
    主段=标签.replace('_','-').split('-')[0].lower()#zh_CN、zh-Hans-CN 都收出 zh
    if 主段 in 星期词汇表:
        return 主段
    return 'en'

def 解析语言(语言:object)->str:
    '校验配置里点名的语言。不在八种条目里时抛，不静默改成英文'
    if 语言 not in 星期词汇表:
        消息='latest-reminder：不支持的语言 '+紧凑json编码(语言)
        raise 最新提醒错误(消息)
    return 语言

class 最新提醒工具:
    '围绕提醒时区名解析的操作'

    @staticmethod
    def 解析时区(时区名:str)->object:
        'IANA 时区名对应的时区对象；系统不接受这个名字时抛，不退回任何默认时区'
        try:
            return 区时(时区名)
        except (时区未找到,ValueError,KeyError) as 错误:
            消息='latest-reminder：非法的 IANA timeZone '+紧凑json编码(时区名)
            raise 最新提醒错误(消息) from 错误

################################ 渲染 ################################
def 渲染提醒(此刻毫秒:int,时区:object,语言:str)->str:
    '渲染「年-月-日,星期,,平台,语言自称」一行。位置段固定为空：宿主没有人所在的位置'
    时刻=(纪元起点+时间差(milliseconds=此刻毫秒)).astimezone(时区)
    日期文本=f'{时刻.year:04d}-{时刻.month:02d}-{时刻.day:02d}'
    自称,星期名=星期词汇表[语言]
    return 日期文本+','+星期名[时刻.weekday()]+',,'+平台名+','+自称
