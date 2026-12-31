'Telegram 重启后要留下授权密钥和可重建的状态。授权按账号一条凭据记录，游标、对端缓存与长回调放在 im_telegram 域'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查,Literal
lazy import re
lazy from pydantic import BaseModel,ConfigDict,Field,RootModel,ValidationError
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...存储.存储域 import 域声明,域表
lazy from ...凭据.凭据 import 凭证工具,授权记录
lazy from .异常 import 即时通讯telegram存储错误

__all__=['授权键工具','telegram域声明','telegram存储','表名表','域名称']

插件名='im-telegram-store'
域名称='im_telegram'
域版本=1
授权记录种类='grant'
账号形态=re.compile(r'^telegram:(user:)?([0-9]+)\Z',re.ASCII)

class 授权模式(BaseModel):
    '一次 Telegram 账号授权的已存形态'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    版本:Literal[1]=Field(alias='v',description='授权记录格式版本')
    键表:dict[str,str]=Field(alias='keys',description='密钥名到密钥')
    值表:dict[str,str]=Field(alias='kv',description='附加键值')


class 游标模式(RootModel[dict[str,int]]):
    '一张表的游标：键到已读位置'
    model_config=ConfigDict(frozen=True)


class 对端模式(BaseModel):
    '一个 Telegram 对端的缓存'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    标识:float=Field(alias='id',description='对端标识')
    访问哈希:str=Field(alias='accessHash',description='访问哈希')
    是最小:bool=Field(alias='isMin',description='是否最小信息')
    用户名表:tuple[str,...]=Field(alias='usernames',description='已知用户名')
    更新时刻:float=Field(alias='updated',description='更新时刻的纪元毫秒')
    电话:str|None=Field(None,alias='phone',description='电话')
    完整度:str=Field(alias='complete',description='信息完整度')


class 回调模式(BaseModel):
    '一条内联键盘回调'
    model_config=ConfigDict(extra='allow',populate_by_name=True,frozen=True)
    标识:str=Field(alias='id',description='回调标识')
    数据:str|None=Field(None,alias='data',description='回调数据')
    时刻:float=Field(alias='time',description='时刻的纪元毫秒')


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

class 授权键工具:
    'Telegram 账号到授权凭据键'
    @staticmethod
    def 授权键(账号:str)->str:
        '账号的授权凭据键。account 是适配器的机器人标识 telegram:<id> 或 telegram:user:<id>'
        匹配=账号形态.fullmatch(账号)
        if 匹配 is None:
            raise 即时通讯telegram存储错误(f'无法为账号 {账号!r} 定位授权记录：它不是 telegram:<id> 或 telegram:user:<id>')
        类别='user' if 匹配.group(1) is not None else 'bot'
        return 凭证工具.凭证键(插件名,类别+'-'+匹配.group(2))


class telegram存储:
    'telegram-store 服务：授权走凭据面，状态走已打开的 im_telegram 域'
    def __init__(自身,上下文:上下文,域:object):
        '记下凭据所在上下文与已打开的域'
        自身.上下文=上下文
        自身.域=域

    def 读取授权(自身,账号:str)->dict|None:
        '读回账号授权。没有记录，或记录不是本适配器写的，都当没有'
        记录=自身.上下文.credentials.读取记录(授权键工具.授权键(账号))
        if 记录 is None or 记录.种类!=授权记录种类:
            return None
        try:
            return 授权模式.model_validate(记录.载荷).model_dump(by_alias=True)
        except ValidationError:
            #另一种形态的记录不是本适配器写的，重新登录会覆盖它
            自身.上下文.日志.警告(f'im-telegram-store：账号 {账号} 的已存授权不符合 schema，已忽略')
            return None

    def 写入授权(自身,账号:str,授权:dict|None):
        '写入账号授权；授权是 None 时删掉这条记录'
        键=授权键工具.授权键(账号)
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
            表名表[表名].model_validate(值)
        except ValidationError:
            raise 即时通讯telegram存储错误(f'无法写入 {域名称} 的表 {表名}：账号 {账号} 的记录不符合 schema') from None
        自身.域[表名][账号]=值
