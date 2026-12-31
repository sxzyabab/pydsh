'Telegram 适配器的持久存储：授权密钥存成凭据记录，更新游标、对端缓存与长回调表放进 im_telegram 域'
lazy from . import 异常,存储,插件
lazy from .插件 import 即时通讯telegram存储插件
lazy from .异常 import 即时通讯telegram存储错误

__all__=['即时通讯telegram存储插件','即时通讯telegram存储错误']

default=插件.即时通讯telegram存储插件
