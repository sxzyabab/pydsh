'Telegram 重启后要留下授权密钥和可重建的状态。授权按账号一条凭据记录，游标、对端缓存与长回调放在 im_telegram 域'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import re
if 仅类型检查:
    from ...依赖.cordis import 上下文
from ...依赖.schemastery import (
    字典字段,
    字符串字段,
    整数字段,
    布尔字段,
    数字字段,
    列表字段,
    常量字段,
    数据校验错误,
)
from ...存储.存储域 import 域声明,域表
from ...凭据.凭据 import 凭证键,授权记录
from .异常 import 即时通讯telegram存储错误

__all__=['授权键','telegram域声明','telegram存储','表名表','域名称']

插件名='im-telegram-store'
域名称='im_telegram'
域版本=1
授权记录种类='grant'
账号形态=re.compile(r'^telegram:(user:)?([0-9]+)\Z',re.ASCII)

授权模式=字典字段(字典结构={
    'v':常量字段(1),
    'keys':字典字段(键值结构=(字符串字段(),字符串字段())),
    'kv':字典字段(键值结构=(字符串字段(),字符串字段())),
})

游标模式=字典字段(键值结构=(字符串字段(),整数字段()))

对端模式=字典字段(字典结构={
    'id':数字字段(),
    'accessHash':字符串字段(),
    'isMin':布尔字段(),
    'usernames':列表字段(字符串字段()),
    'updated':数字字段(),
    'phone':字符串字段(可空=True),
    'complete':字符串字段(),
})

回调模式=字典字段(字典结构={
    'id':字符串字段(),
    'data':字符串字段(可空=True),
    'time':数字字段(),
})

表名表={
    'cursors':游标模式,
    'peers':对端模式,
    'callbacks':回调模式,
}

telegram域声明=域声明(
    名称=域名称,
    版本=域版本,
    表声明项=(
        ('cursors',域表(游标模式)),
        ('peers',域表(对端模式)),
        ('callbacks',域表(回调模式)),
    ),
    坏记录策略='backup-and-skip',#每条记录平台都能重建，读不回来的那条挪出可读集而不是让整个域打不开
)

def 授权键(账号:str)->str:
    '账号的授权凭据键。account 是适配器的机器人标识 telegram:<id> 或 telegram:user:<id>'
    匹配=账号形态.fullmatch(账号)
    if 匹配 is None:
        raise 即时通讯telegram存储错误(f'无法为账号 {账号!r} 定位授权记录：它不是 telegram:<id> 或 telegram:user:<id>')
    类别='user' if 匹配.group(1) is not None else 'bot'
    return 凭证键(插件名,类别+'-'+匹配.group(2))

class telegram存储:
    'telegram-store 服务：授权走凭据面，状态走已打开的 im_telegram 域'
    def __init__(自身,上下文:上下文,域:object):
        '记下凭据所在上下文与已打开的域'
        自身.上下文=上下文
        自身.域=域

    def 读取授权(自身,账号:str)->dict|None:
        '读回账号授权。没有记录，或记录不是本适配器写的，都当没有'
        记录=自身.上下文.credentials.读取记录(授权键(账号))
        if 记录 is None or 记录.种类!=授权记录种类:
            return None
        try:
            return 授权模式.校验数据(记录.载荷)
        except 数据校验错误:
            #另一种形态的记录不是本适配器写的，重新登录会覆盖它
            自身.上下文.日志.警告(f'im-telegram-store：账号 {账号} 的已存授权不符合 schema，已忽略')
            return None

    def 写入授权(自身,账号:str,授权:dict|None):
        '写入账号授权；授权是 None 时删掉这条记录'
        键=授权键(账号)
        if 授权 is None:
            自身.上下文.credentials.删除记录(键)
            return
        def 换新(当前:object)->object:
            '凭据面的读改写回调：整条替换，不看当前记录'
            return 授权记录(授权记录种类,授权)
        自身.上下文.credentials.修改记录(键,换新)

    def 读取状态(自身,账号:str,表名:str)->object:
        '读一张状态表里该账号的记录；从未写过就是 None'
        表=自身.域[表名]
        if 账号 not in 表:
            return None
        return 表[账号]

    def 写入状态(自身,账号:str,表名:str,值:object):
        '写入一张状态表里该账号的记录，先按该表的 schema 校验'
        try:
            表名表[表名].校验数据(值)
        except 数据校验错误:
            raise 即时通讯telegram存储错误(f'无法写入 {域名称} 的表 {表名}：账号 {账号} 的记录不符合 schema') from None
        自身.域[表名][账号]=值
