'机器人在连接器之外的两种身份：准入规则标识与凭据记录键'
from __future__ import annotations
lazy from ...凭据.凭据 import 凭证工具
lazy from .异常 import 即时通讯连接器配置错误

__all__=['连接器键工具']

凭据作用域='im-connector'


class 连接器键工具:
    '机器人在连接器之外的两种身份。两者都由机器人标识推出，键名规则只在这里'
    @staticmethod
    def 生成准入规则标识(机器人标识:str)->str:
        '一个机器人的准入规则标识，形如 im-connector:<机器人标识>'
        return 凭据作用域+':'+机器人标识

    @staticmethod
    def 生成机器人凭据键(机器人标识:str)->str:
        '一个机器人密钥的凭据记录键，形如 im-connector/<机器人标识>'
        try:
            return 凭证工具.凭证键(凭据作用域,机器人标识)
        except TypeError as 错误:
            raise 即时通讯连接器配置错误(f'无法为机器人 {机器人标识!r} 定位密钥记录：{错误}') from None
